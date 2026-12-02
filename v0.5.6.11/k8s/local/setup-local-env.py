"""Configure .env.local; requer `pip install argon2-cffi cryptography` no host.
A senha é solicitada no console sem eco. Não publica nem envia credenciais.
"""
from pathlib import Path
import getpass
import secrets
from argon2 import PasswordHasher
from cryptography.fernet import Fernet

root=Path(__file__).resolve().parent
dest=root/'.env.local'
if dest.exists():
    raise SystemExit('.env.local já existe; preserve suas chaves e senha. Não sobreescrever.')
senha=getpass.getpass('Escolha a senha do administrador local: ')
if len(senha)<12:
    raise SystemExit('Senha mínima: 12 caracteres.')
template=(root/'.env.local.example').read_text(encoding='utf-8')
# Strings entre aspas simples no .env são literais para evitar expansão de $argon2id$.
template=template.replace('LOCAL_ADMIN_PASSWORD_HASH=', "LOCAL_ADMIN_PASSWORD_HASH='"+PasswordHasher().hash(senha)+"'")
template=template.replace('CREDENTIAL_ENCRYPTION_KEY=','CREDENTIAL_ENCRYPTION_KEY='+Fernet.generate_key().decode())
for key in ('MYSQL_PASSWORD', 'MYSQL_ROOT_PASSWORD', 'RABBITMQ_PASSWORD', 'LDAP_ADMIN_PASSWORD', 'LDAP_CONFIG_PASSWORD'):
    template = template.replace(key+'=\n', key+'='+secrets.token_urlsafe(24)+'\n')
with dest.open('x', encoding='utf-8') as stream:
    stream.write(template)
print('Arquivo .env.local criado. Não altere CREDENTIAL_ENCRYPTION_KEY após cadastrar dados.')
