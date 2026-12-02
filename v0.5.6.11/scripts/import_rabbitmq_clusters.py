#!/usr/bin/env python3
"""Valida um CSV e cadastra clusters RabbitMQ pela API do Portal."""

import argparse
import csv
from getpass import getpass
from http.cookiejar import CookieJar
import json
import os
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, HTTPCookieProcessor, Request, build_opener


REQUIRED = {"nome", "org_datadog", "ambiente", "dns", "tag_fila", "tag_vhost"}
OPTIONAL = {
    "tag_cluster", "valor_tag_cluster", "dimensoes_extras", "metrica_mensagens",
    "metrica_consumidores", "tipo_conexao", "protocolo", "porta",
    "usuario_rabbitmq", "senha_env",
}
TAG_KEY = re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,119}")


class PortalError(Exception):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class RejectRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Portal:
    def __init__(self, url):
        parts = urlsplit(url)
        if (not parts.hostname or parts.username or parts.password or parts.query or parts.fragment
                or parts.path not in ("", "/", "/api", "/api/")):
            raise ValueError("Use a URL do Portal, sem credenciais ou rota adicional.")
        if parts.scheme != "https" and not (
            parts.scheme == "http" and parts.hostname in ("localhost", "127.0.0.1", "::1")
        ):
            raise ValueError("Use HTTPS, exceto no laboratório acessado pelo loopback.")
        self.origin = f"{parts.scheme}://{parts.netloc}"
        self.opener = build_opener(RejectRedirects(), HTTPCookieProcessor(CookieJar()))
        self.csrf = None
        self.session = None

    def request(self, route, data=None):
        headers = {"Accept": "application/json"}
        if self.session:
            headers["Cookie"] = f"rmp_session={self.session}"
        if data is not None:
            headers.update({"Content-Type": "application/json", "Origin": self.origin})
            if self.csrf:
                headers["X-CSRF-Token"] = self.csrf
        req = Request(self.origin + "/api" + route, headers=headers,
                      data=json.dumps(data).encode() if data is not None else None)
        try:
            with self.opener.open(req, timeout=120) as response:
                body = response.read()
        except HTTPError as exc:
            raise PortalError(f"HTTP {exc.code} em {route}", status=exc.code) from None
        except (URLError, TimeoutError):
            raise PortalError(f"Falha de conexão ou tempo limite em {route}") from None
        try:
            return json.loads(body) if body else None
        except (ValueError, UnicodeError):
            raise PortalError(f"Resposta não JSON em {route}. Confira a URL do Portal.") from None

    def authenticate(self, use_entra_session):
        if use_entra_session:
            self.session = getpass("Valor do cookie rmp_session da sua sessão Entra: ").strip()
            if not re.fullmatch(r"[A-Za-z0-9_-]+", self.session):
                raise ValueError("O valor do cookie da sessão é inválido.")
        else:
            self.request("/auth/local/login", {"password": getpass("Senha do administrador local: ")})
        account = self.request("/auth/me")
        self.csrf = account.get("csrf_token")
        if not self.csrf or not (account.get("is_admin") or account.get("is_observability")):
            raise PortalError("Use uma conta Admin ou Observability com permissão para cadastrar clusters.")


def read_rows(path, delimiter):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter=delimiter)
        fields = reader.fieldnames or []
        missing = REQUIRED - set(fields)
        unknown = set(fields) - REQUIRED - OPTIONAL
        if missing or unknown or len(fields) != len(set(fields)):
            raise ValueError(f"Cabeçalho inválido. Ausentes: {', '.join(sorted(missing)) or 'nenhuma'}. "
                             f"Desconhecidas: {', '.join(sorted(unknown)) or 'nenhuma'}. Confira duplicatas.")
        seen = set()
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Linha {reader.line_num}: número de campos diferente do cabeçalho.")
            clean = {key: value.strip() for key, value in row.items()}
            if not any(clean.values()):
                continue
            empty = sorted(key for key in REQUIRED if not clean[key])
            if empty:
                raise ValueError(f"Linha {reader.line_num}: campos vazios: {', '.join(empty)}.")
            name = clean["nome"].casefold()
            if name in seen:
                raise ValueError(f"Linha {reader.line_num}: nome de cluster duplicado no CSV.")
            seen.add(name)
            yield reader.line_num, clean


def build_payload(row, org, maintenance, default_user, default_password_env, *, apply):
    name = row["nome"]
    environment = row["ambiente"].lower()
    connection = row.get("tipo_conexao") or "management_api"
    protocol = row.get("protocolo") or "https"
    if len(name) > 160 or environment not in ("dev", "uat", "prod"):
        raise ValueError("Informe um nome de até 160 caracteres e ambiente dev, uat ou prod.")
    if connection not in ("management_api", "prometheus_metrics") or protocol not in ("http", "https"):
        raise ValueError("Tipo de conexão ou protocolo inválido.")
    host = row["dns"]
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,255}|\[[0-9A-Fa-f:]+\]", host):
        raise ValueError("Informe somente o host RabbitMQ em dns. Use a coluna porta para a porta.")
    port = row.get("porta") or ("15692" if connection == "prometheus_metrics" else "15672")
    if not port.isascii() or not port.isdecimal() or not 1 <= int(port) <= 65535:
        raise ValueError("Porta inválida.")

    cluster_key = row.get("tag_cluster") or ""
    queue_key, vhost_key = row["tag_fila"], row["tag_vhost"]
    keys = [key for key in (cluster_key, queue_key, vhost_key) if key]
    if any(not TAG_KEY.fullmatch(key) for key in keys) or len({key.lower() for key in keys}) != len(keys):
        raise ValueError("As chaves de tags devem ser válidas e distintas.")
    used = {key.lower() for key in (*keys, cluster_key or "rabbitmq_cluster")}
    dimensions = []
    if raw := row.get("dimensoes_extras"):
        for expression in raw.split("|"):
            key, separator, value = (part.strip() for part in expression.partition("="))
            if (not separator or not TAG_KEY.fullmatch(key) or key.lower() in used
                    or not value or len(value) > 255 or any(char in value for char in ",{}\\\r\n*")):
                raise ValueError("Dimensão extra inválida. Use chave=valor com valor fixo e sem duplicar tags.")
            used.add(key.lower())
            dimensions.append({"key": key, "value": value})
    if len(dimensions) > 25 or (not cluster_key and not dimensions):
        raise ValueError("Sem tag_cluster, informe dimensões extras fixas que identifiquem o cluster na org.")
    cluster_value = row.get("valor_tag_cluster") or name
    if (not cluster_key and row.get("valor_tag_cluster")) or len(cluster_value) > 255 or any(
        char in cluster_value for char in ",{}\\\r\n*"
    ):
        raise ValueError("valor_tag_cluster é inválido ou foi preenchido sem tag_cluster.")

    user = row.get("usuario_rabbitmq") or default_user or ""
    password_env = row.get("senha_env") or default_password_env or ""
    if len(user) > 180 or (password_env and not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", password_env)):
        raise ValueError("Usuário RabbitMQ ou nome de variável de senha inválido.")
    if connection == "management_api" and (not user or not password_env):
        raise ValueError("A Management API exige usuário RabbitMQ e variável de ambiente da senha.")
    if bool(user) != bool(password_env):
        raise ValueError("Informe usuário e variável de senha juntos, ou ambos vazios no Prometheus.")
    if apply and password_env and not os.environ.get(password_env):
        raise ValueError(f"Defina a variável {password_env} no terminal.")
    payload = {
        "name": name, "environment": environment, "dns": host, "protocol": protocol, "api_port": int(port),
        "connection_type": connection, "api_username": user, "datadog_org_id": org["id"],
        "datadog_use_cluster_dimension": bool(cluster_key), "datadog_extra_dimensions": dimensions,
        "datadog_queue_tag_key": queue_key, "datadog_vhost_tag_key": vhost_key,
        "datadog_maintenance_requested": maintenance,
    }
    if cluster_key:
        payload.update(datadog_cluster_tag_key=cluster_key, datadog_cluster_tag_value=cluster_value)
    for column, field in (("metrica_mensagens", "datadog_metric_messages"),
                          ("metrica_consumidores", "datadog_metric_consumers")):
        if row.get(column):
            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,254}", row[column]):
                raise ValueError(f"Nome Datadog inválido em {column}.")
            payload[field] = row[column]
    return payload, password_env


def import_clusters(portal, rows, args):
    orgs = portal.request("/admin/datadog-orgs")
    existing = {row["name"].casefold(): row for row in portal.request("/clusters")}
    errors = []
    prepared = []
    skipped = 0
    existing_pending = 0
    for line, row in rows:
        try:
            lookup = row["org_datadog"]
            matches = [org for org in orgs if org["name"].casefold() == lookup.casefold()]
            if not matches and lookup.isdecimal():
                matches = [org for org in orgs if str(org["id"]) == lookup]
            if len(matches) != 1 or not matches[0]["is_active"]:
                raise ValueError("Organização Datadog ausente, ambígua ou inativa.")
            org = matches[0]
            if old := existing.get(row["nome"].casefold()):
                if old["datadog_org_id"] != org["id"]:
                    raise ValueError("Já existe um cluster com este nome vinculado a outra organização.")
                print(f"IGNORADO linha {line}: {row['nome']} já cadastrado (ID {old['id']}).")
                if old.get("datadog_maintenance_requested") and not old.get("datadog_downtime_id"):
                    print("  Manutenção pendente. Confira o estado no formulário do cluster.")
                    existing_pending += 1
                skipped += 1
                continue
            if args.maintenance and not org.get("has_credentials"):
                raise ValueError("A organização não possui credenciais para solicitar manutenção.")
            payload, password_env = build_payload(row, org, args.maintenance, args.rabbit_user,
                                                   args.rabbit_password_env, apply=args.apply)
            prepared.append((line, payload, password_env))
        except ValueError as exc:
            errors.append(f"Linha {line}: {exc}")
    if errors:
        for error in errors:
            print(error)
        print("Corrija o CSV e repita a validação. Nenhum cadastro foi enviado.")
        return 1

    print(f"{len(prepared)} novos; {skipped} já cadastrados; manutenção {'solicitada' if args.maintenance else 'desabilitada'}.")
    if not args.apply:
        for line, payload, _ in prepared:
            print(f"PREVISTO linha {line}: {payload['name']} → org {payload['datadog_org_id']}")
        return int(bool(existing_pending))

    created = failed = 0
    pending = existing_pending
    for line, payload, password_env in prepared:
        try:
            secret = os.environ.get(password_env, "") if password_env else ""
            result = portal.request("/clusters", {**payload, "api_password": secret})
        except PortalError as exc:
            failed += 1
            print(f"FALHA linha {line}: {payload['name']}. {exc}.")
            if exc.status in (401, 403, 429) or exc.status is None or exc.status >= 500:
                print("Lote interrompido. Confira o Portal e repita o comando para retomar.")
                break
        else:
            created += 1
            waiting = args.maintenance and not result.get("datadog_downtime_id")
            pending += waiting
            state = "manutenção pendente" if waiting else "manutenção confirmada" if args.maintenance else "manutenção desabilitada"
            print(f"CRIADO linha {line}: {payload['name']} (ID {result['id']}, {state}).")
    print(f"Resumo: {created} criados, {skipped} ignorados, {failed} falhas, {pending} manutenções pendentes.")
    return int(bool(failed or pending))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--portal", required=True, help="URL do Portal, por exemplo https://portal.dev.example")
    parser.add_argument("--csv", required=True, type=Path, help="planilha exportada para CSV UTF-8")
    parser.add_argument("--delimiter", choices=(";", ","), default=";", help="separador do CSV (padrão: ;)")
    parser.add_argument("--apply", action="store_true", help="cadastrar após validar; sem esta opção apenas simula")
    parser.add_argument("--maintenance", action="store_true", help="solicitar manutenção por cluster no Datadog")
    parser.add_argument("--entra-session", action="store_true", help="usar seu cookie Entra, solicitado sem eco")
    parser.add_argument("--rabbit-user", help="usuário RabbitMQ comum às linhas sem usuário")
    parser.add_argument("--rabbit-password-env", help="nome da variável de senha comum às linhas sem senha_env")
    args = parser.parse_args()
    try:
        rows = list(read_rows(args.csv, args.delimiter))
        if not rows:
            raise ValueError("O CSV não tem linhas para importar.")
        portal = Portal(args.portal)
        try:
            portal.authenticate(args.entra_session)
            return import_clusters(portal, rows, args)
        finally:
            if portal.csrf and not args.entra_session:
                try:
                    portal.request("/auth/logout", {})
                except PortalError:
                    pass
    except (OSError, ValueError, PortalError, csv.Error) as exc:
        print(f"Erro: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
