from datetime import timedelta

from django.core import mail
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from apps.users.models import User
from apps.services.models import Service
from apps.appointments.models import Appointment
from apps.appointments.tasks import check_upcoming_appointments

class AgendamentosTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.future_date = (timezone.now() + timedelta(days=7)).isoformat()
        self.user = User.objects.create_user(
            email = 'testUserAgendamento@email.com',
            name='TestUserAgendamento',
            password='testagendamentopassword',
        )
        self.user2 = User.objects.create_user(
            email = 'testUser2@email.com',
            name = 'User2Test',
            password = 'testUser2'
        )
        self.service = Service.objects.create(
            name='servicoteste',
            price='100.00',
            description='description teste',
            duration='30'
        )
        response = self.client.post('/api/token/', {
            'email': 'testUserAgendamento@email.com',
            'password': 'testagendamentopassword',
        })
        response2 = self.client.post('/api/token/', {
            'email': 'testUser2@email.com',
            'password': 'testUser2',
        })
        self.token = response.data['access']
        self.token2 = response2.data['access']
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + self.token)
        
    def test_create_agendamento(self):
        response = self.client.post('/api/appointments/', {
            'service': self.service.id,
            'appointment_date': self.future_date
        })
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['user'], self.user.id)
        
    def test_isolamento(self):
        response = self.client.post('/api/appointments/', {
            'service': self.service.id,
            'appointment_date': self.future_date
        })
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + self.token2)
        response = self.client.get('/api/appointments/')
        self.assertEqual(len(response.data), 0)
        
    def test_cancelamento(self):
        response = self.client.post('/api/appointments/', {
            'service': self.service.id,
            'appointment_date': self.future_date
        })
        appointment_id = response.data['id']
        
        response = self.client.patch(f'/api/appointments/{appointment_id}/', {
            'status': 'canceled'
        })
        self.assertEqual(response.data['status'], 'canceled')
        
    def test_agendamento_data_passado(self):
        response = self.client.post('/api/appointments/', {
            'service': self.service.id,
            # Data no passado, apenas para ajudar a entender 
            'appointment_date': "2025-05-30T10:00:00"
        })
        self.assertEqual(response.status_code, 400)
        self.assertIn('O agendamento deve ser no futuro', str(response.data))

    def create_upcoming(self, **extra):
        return Appointment.objects.create(
            user=self.user,
            service=self.service,
            appointment_date=timezone.now() + timedelta(hours=1),
            **extra,
        )

    def test_lembrete_enviado_uma_unica_vez(self):
        self.create_upcoming()
        check_upcoming_appointments()
        check_upcoming_appointments()
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.user.email])

    def test_cancelado_nao_recebe_lembrete(self):
        self.create_upcoming(status=Appointment.Status.CANCELED)
        check_upcoming_appointments()
        self.assertEqual(len(mail.outbox), 0)

    def test_remarcar_reativa_lembrete(self):
        appointment = self.create_upcoming(reminder_sent=True)
        response = self.client.patch(f'/api/appointments/{appointment.id}/', {
            'appointment_date': (timezone.now() + timedelta(minutes=90)).isoformat()
        })
        self.assertEqual(response.status_code, 200)
        check_upcoming_appointments()
        self.assertEqual(len(mail.outbox), 1)

    def test_cancelar_agendamento_que_ja_passou(self):
        appointment = self.create_upcoming()
        Appointment.objects.filter(id=appointment.id).update(
            appointment_date=timezone.now() - timedelta(days=1)
        )
        response = self.client.patch(f'/api/appointments/{appointment.id}/', {
            'status': 'canceled'
        })
        self.assertEqual(response.status_code, 200)
