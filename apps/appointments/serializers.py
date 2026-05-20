from rest_framework import serializers
from apps.appointments.models import Appointment
from django.utils import timezone

class AppointmentSerializer(serializers.ModelSerializer): 
    def validate_appointment_date(self, value):
        if value < timezone.now():
            raise serializers.ValidationError("O agendamento deve ser no futuro")
        return value
    
    class Meta:
        model = Appointment
        fields = ['id', 'user', 'service', 'appointment_date', 'created_at', 'status']
        read_only_fields = ['user','created_at']

