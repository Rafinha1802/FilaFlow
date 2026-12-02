"""Explicit platform bootstrap. Reads password interactively, never seeds defaults."""
import argparse
from getpass import getpass
from dotenv import load_dotenv
from app.v2.common import database,email,uid
from app.services.auth import password_hasher


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--env-file',required=True)
    parser.add_argument('--email',required=True)
    parser.add_argument('--name',required=True)
    args=parser.parse_args()
    load_dotenv(args.env_file)
    password=getpass('Senha da plataforma (mínimo 10 caracteres): ')
    if len(password)<10 or password!=getpass('Confirme a senha: '):
        parser.error('Senha curta ou confirmação diferente.')
    with database() as conn:
        conn.execute('INSERT INTO accounts(id,email,name,password_hash,is_active,email_verified_at,is_platform) '
            'VALUES (%s,%s,%s,%s,true,now(),true)',(uid(),email(args.email),args.name,password_hasher.hash(password)))
    print('Conta de plataforma criada. Nenhuma empresa foi alterada.')


if __name__=='__main__':
    main()
