import logging
from email.mime.image import MIMEImage

from django.conf import settings
from django.core.mail import EmailMultiAlternatives

logger = logging.getLogger(__name__)


class EmailServiceError(Exception):
    """Se lanza cuando no se pudo enviar el correo por SMTP."""


def enviar_correo(to, subject, html, text=None, imagenes=None, reply_to=None):
    """
    Envía un correo por SMTP (Gmail) usando el remitente de EMAIL_HOST_USER.

    `to` puede ser un email o una lista de emails.
    `imagenes` es un dict {cid: ruta_del_archivo} para imágenes incrustadas;
    en el HTML se referencian como src="cid:<cid>".
    Lanza EmailServiceError si falta la configuración o si el envío falla.
    """
    if not settings.EMAIL_HOST_USER or not settings.EMAIL_HOST_PASSWORD:
        raise EmailServiceError("EMAIL_HOST_USER o EMAIL_HOST_PASSWORD no están configurados en .env")

    destinatarios = [to] if isinstance(to, str) else list(to)

    msg = EmailMultiAlternatives(
        subject=subject,
        body=text or "",
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=destinatarios,
        reply_to=reply_to,
    )
    if html:
        msg.attach_alternative(html, "text/html")

    if imagenes:
        for cid, ruta in imagenes.items():
            with open(ruta, "rb") as f:
                imagen = MIMEImage(f.read())
            imagen.add_header("Content-ID", f"<{cid}>")
            imagen.add_header("Content-Disposition", "inline", filename=f"{cid}.png")
            msg.attach(imagen)

    try:
        return msg.send()
    except Exception as e:
        logger.exception("Error enviando correo por SMTP a %s", destinatarios)
        raise EmailServiceError(str(e)) from e
