from django.db import models

class Antecedente(models.Model):
    # Definimos categorías comunes
    CATEGORIA_CHOICES = [
        ('CARDIO', 'Cardiovascular'),
        ('METAB', 'Metabólico / Endocrino'),
        ('RESP', 'Respiratorio'),
        ('QUIR', 'Quirúrgico'),
        ('ALER', 'Alergias'),
        ('FAM', 'Antecedentes Familiares'),
        ('OTRO', 'Otros'),
    ]

    # Relación con el Paciente (cuando el Integrante 1 cree el modelo Paciente)
    # Por ahora usamos una referencia genérica en cadena o ID para no trabarnos
    paciente_id = models.IntegerField(help_text="ID del paciente al que pertenece este antecedente")
    categoria = models.CharField(max_length=10, choices=CATEGORIA_CHOICES, default='OTRO')
    descripcion = models.CharField(max_length=255, help_text="Ej: Hipertensión arterial, Diabetes Tipo 2, Alergia a Penicilina")
    observaciones = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name = "Antecedente Médico"
        verbose_name_plural = "Antecedentes Médicos"

    def __str__(self):
        return f"{self.get_categoria_display()}: {self.descripcion}"


class ConsultaMedica(models.Model):
    # Vinculación temporal por ID mientras el Integrante 1 arma el modelo de Paciente
    paciente_id = models.IntegerField(help_text="ID del paciente")
    medico_id = models.IntegerField(help_text="ID del médico que realiza la consulta")
    
    fecha_hora = models.DateTimeField(auto_now_add=True, verbose_name="Fecha y Hora")
    
    # Motivo de la consulta
    motivo_consulta = models.TextField(verbose_name="Motivo de Consulta")
    
    # Medicación actual
    medicamentos = models.TextField(blank=True, null=True, verbose_name="Medicamentos que toma")
    
    # Examen Físico
    examen_fisico = models.TextField(blank=True, null=True, verbose_name="Examen Físico")
    
    # Evolución clínica
    evolucion = models.TextField(verbose_name="Evolución / Observaciones clínicas")
    
    # Epicrisis (Resumen o cierre del cuadro/alta)
    epicrisis = models.TextField(blank=True, null=True, verbose_name="Epicrisis")

    class Meta:
        verbose_name = "Consulta Médica"
        verbose_name_plural = "Consultas Médicas"
        ordering = ['-fecha_hora']  # Muestra primero las consultas más recientes

    def __str__(self):
        return f"Consulta del {self.fecha_hora.strftime('%d/%m/%Y')} - Paciente ID: {self.paciente_id}"