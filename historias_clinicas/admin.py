from django.contrib import admin
from .models import Antecedente, ConsultaMedica

@admin.register(Antecedente)
class AntecedenteAdmin(admin.ModelAdmin):
    list_display = ('paciente_id', 'categoria', 'descripcion')
    list_filter = ('categoria',)
    search_fields = ('descripcion', 'observaciones')

@admin.register(ConsultaMedica)
class ConsultaMedicaAdmin(admin.ModelAdmin):
    list_display = ('fecha_hora', 'paciente_id', 'medico_id', 'motivo_consulta')
    search_fields = ('motivo_consulta', 'evolucion')
    list_filter = ('fecha_hora',)