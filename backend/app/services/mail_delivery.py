"""Transactional SMTP outbox. Failed delivery stays retryable, never logged with links."""
import os
import smtplib
from email.message import EmailMessage
from app.v2.common import database


def deliver_mail_batch(limit=20):
    host=os.getenv('SMTP_HOST')
    if not host:
        return 0
    sent=0
    for _ in range(limit):
        with database() as conn:
            row=conn.execute('SELECT * FROM mail_outbox WHERE sent_at IS NULL AND next_attempt_at<=now() '
                'ORDER BY id FOR UPDATE SKIP LOCKED LIMIT 1').fetchone()
            if not row:
                break
            message=EmailMessage()
            message['From']=os.getenv('SMTP_FROM','noreply@temfyla.local')
            message['To']=row['recipient']
            message['Subject']=row['subject']
            message.set_content(row['body'])
            try:
                with smtplib.SMTP(host,int(os.getenv('SMTP_PORT','1025')),timeout=5) as smtp:
                    if os.getenv('SMTP_TLS')=='1':
                        smtp.starttls()
                    if os.getenv('SMTP_USER'):
                        smtp.login(os.environ['SMTP_USER'],os.environ['SMTP_PASSWORD'])
                    smtp.send_message(message)
                conn.execute('UPDATE mail_outbox SET sent_at=now(),attempts=attempts+1 WHERE id=%s',(row['id'],))
                sent+=1
            except (OSError,smtplib.SMTPException):
                conn.execute("UPDATE mail_outbox SET attempts=attempts+1,next_attempt_at=now()+interval '1 minute' WHERE id=%s",(row['id'],))
    return sent
