from django.utils import timezone
from rest_framework import serializers
from apps.appointments.models import Appointment

class AppointmentSerializer(serializers.ModelSerializer):

    def validate_appointment_date(self, value):
        # Reenviar a mesma data (ex.: PUT que só muda o status) continua permitido
        if self.instance and self.instance.appointment_date == value:
            return value
        if value <= timezone.now():
            raise serializers.ValidationError('O agendamento deve ser no futuro.')
        return value

    def update(self, instance, validated_data):
        # Ao remarcar, o lembrete precisa ser enviado de novo para a nova data
        new_date = validated_data.get('appointment_date', instance.appointment_date)
        if new_date != instance.appointment_date:
            instance.reminder_sent = False
        return super().update(instance, validated_data)

    class Meta:
        model = Appointment
        fields = ['id', 'user', 'service', 'appointment_date', 'created_at', 'status']
        read_only_fields = ['user', 'created_at']
