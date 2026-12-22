from django.conf import settings
from celery import shared_task
from django.core.mail import send_mail
from apps.appointments.models import Appointment
from datetime import timedelta
from django.utils import timezone

@shared_task
def send_confirmation_email(appointment_id):
    appointment = Appointment.objects.get(id=appointment_id)
    
    subject = f'Confirmação de agendamento, cliente: {appointment.user.name}'
    message = f'Olá, {appointment.user.name} seu serviço agendado é: {appointment.service.name} as {appointment.appointment_date}'
    from_email = settings.DEFAULT_FROM_EMAIL
    recipient_list = [appointment.user.email]
    
    send_mail(subject, message, from_email, recipient_list)
    
@shared_task
def send_reminder_email(appointment_id):
    # Ignora se foi cancelado, excluído ou já lembrado enquanto a tarefa estava na fila
    appointment = Appointment.objects.filter(
        id=appointment_id,
        status=Appointment.Status.SCHEDULED,
        reminder_sent=False,
    ).first()
    if appointment is None:
        return

    subject = f'Passando para lembrar seu agendamento, cliente: {appointment.user.name}'
    message = f'Olá, {appointment.user.name} lembrando do seu agendamento: {appointment.service.name} às {appointment.appointment_date}'
    from_email = settings.DEFAULT_FROM_EMAIL
    recipient_list = [appointment.user.email]
    
    send_mail(subject, message, from_email, recipient_list)
    Appointment.objects.filter(id=appointment.id).update(reminder_sent=True)

@shared_task
def check_upcoming_appointments():
    now = timezone.now()
    limit = now + timedelta(hours=2)
    
    appointments = Appointment.objects.filter(
        appointment_date__gte=now,
        appointment_date__lte=limit,
        status=Appointment.Status.SCHEDULED,
        reminder_sent=False,
    )
    for appointment in appointments:
        send_reminder_email.delay(appointment.id)
