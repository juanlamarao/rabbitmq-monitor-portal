"""Atualiza o bootstrap SQL de DEV e sincroniza os três manifestos da Library."""

import argparse
from pathlib import Path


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
    for environment in ("dev", "uat", "prod"):
        path = directory / f"kubernetes.{environment}.yaml"
        if path.is_file() and path.read_text(encoding="utf-8") == expected:
            continue
        if args.check:
            parser.exit(1, f"Manifesto desatualizado: {path.name}\n")
        path.write_text(expected, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
