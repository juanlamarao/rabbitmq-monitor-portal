"""Atualiza o bootstrap SQL de DEV e sincroniza os três manifestos da Library."""

import argparse
from pathlib import Path
import re


FRONTEND_VARIANT = re.compile(r'(?m)^( +)- name: FRONTEND_VARIANT\n( +)value: (\S+)[ \t]*$')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verificar sem gravar")
    args = parser.parse_args()
    directory = Path(__file__).resolve().parent
    dev = directory / "kubernetes.dev.yaml"
    source = dev.read_text(encoding="utf-8")
    indent = " " * 10
    opening = indent + "cat > '/schema/001_schema.sql' <<'BOOTSTRAP_EOF'\n"
    closing = indent + "BOOTSTRAP_EOF\n"
    if source.count(opening) != 1 or source.count(closing) != 1:
        parser.exit(1, "Delimitadores inválidos no prepare-schema de DEV.\n")
    prefix, block = source.split(opening)
    _, suffix = block.split(closing)
    sql = (directory.parent / "backend/mysql/init/001_schema.sql").read_text(encoding="utf-8")
    if not sql.strip() or "BOOTSTRAP_EOF" in sql.splitlines():
        parser.exit(1, "SQL vazio ou em conflito com o delimitador do shell.\n")
    body = "\n".join(indent + line if line else "" for line in sql.splitlines())
    expected = prefix + opening + body + "\n" + closing + suffix
    if len(FRONTEND_VARIANT.findall(expected)) != 1:
        parser.exit(1, "O manifesto DEV deve definir uma FRONTEND_VARIANT.\n")

    for environment in ("dev", "uat", "prod"):
        path = directory / f"kubernetes.{environment}.yaml"
        current = path.read_text(encoding="utf-8") if path.is_file() else ""
        variant_entry = FRONTEND_VARIANT.search(current)
        variant = variant_entry.group(3).strip("\"'") if variant_entry else "classic"
        if variant not in ("classic", "modern"):
            parser.exit(1, f"FRONTEND_VARIANT inválida em {path.name}.\n")
        rendered = FRONTEND_VARIANT.sub(
            lambda match: f'{match[1]}- name: FRONTEND_VARIANT\n{match[2]}value: "{variant}"',
            expected,
        )
        if current == rendered:
            continue
        if args.check:
            parser.exit(1, f"Manifesto desatualizado: {path.name}\n")
        path.write_text(rendered, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
