from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    Usuario,
    Paciente,
    CategoriaAntecedente,
    ItemAntecedente,
    AntecedentePaciente,
    EstudioComplementario,
    Consulta,
)


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('Información Profesional y Rol', {
            'fields': ('rol', 'matricula', 'especialidad', 'telefono')
        }),
    )
    list_display = ('username', 'first_name', 'last_name', 'rol', 'matricula', 'especialidad', 'is_active')
    list_filter = ('rol', 'is_active', 'is_staff')
    search_fields = ('username', 'first_name', 'last_name', 'matricula', 'dni')


class AntecedentePacienteInline(admin.TabularInline):
    model = AntecedentePaciente
    extra = 1
    autocomplete_fields = ['item']


@admin.register(Paciente)
class PacienteAdmin(admin.ModelAdmin):
    list_display = ('apellido', 'nombre', 'dni', 'fecha_nacimiento', 'edad', 'telefono', 'obra_social', 'activo')
    list_filter = ('activo', 'sexo', 'obra_social')
    search_fields = ('dni', 'apellido', 'nombre', 'numero_afiliado')
    inlines = [AntecedentePacienteInline]
    readonly_fields = ('edad',)


class ItemAntecedenteInline(admin.TabularInline):
    model = ItemAntecedente
    extra = 1


@admin.register(CategoriaAntecedente)
class CategoriaAntecedenteAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'orden', 'activa')
    list_editable = ('orden', 'activa')
    inlines = [ItemAntecedenteInline]


@admin.register(ItemAntecedente)
class ItemAntecedenteAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'categoria', 'activo', 'creado_por')
    list_filter = ('categoria', 'activo')
    search_fields = ('nombre', 'categoria__nombre')


@admin.register(AntecedentePaciente)
class AntecedentePacienteAdmin(admin.ModelAdmin):
    list_display = ('paciente', 'item', 'consulta_carga', 'registrado_por')
    search_fields = ('paciente__dni', 'paciente__apellido', 'item__nombre')


@admin.register(EstudioComplementario)
class EstudioComplementarioAdmin(admin.ModelAdmin):
    list_display = ('paciente', 'categoria', 'fecha_estudio', 'profesional_solicitante', 'archivo')
    list_filter = ('categoria', 'fecha_estudio')
    search_fields = ('paciente__dni', 'paciente__apellido')


@admin.register(Consulta)
class ConsultaAdmin(admin.ModelAdmin):
    list_display = ('paciente', 'profesional', 'fecha', 'motivo_consulta', 'imc')
    list_filter = ('fecha', 'profesional')
    search_fields = ('paciente__dni', 'paciente__apellido', 'motivo_consulta', 'diagnostico')
    readonly_fields = ('imc',)