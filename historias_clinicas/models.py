"""
models.py — Sistema de Gestión Médica "Cenit Salud"

Arquitectura implementada:
    1. Usuario personalizado con 4 roles excluyentes (Secretaría, Profesional,
       Administrador, Admin Médico).
    2. Antecedentes médicos dinámicos y relacionales:
       CategoriaAntecedente -> ItemAntecedente -> AntecedentePaciente.
    3. Estudios complementarios con archivo adjunto y categorías fijas (TextChoices).
    4. Consultas clínicas con examen físico, evolución y vínculo a los estudios /
       antecedentes cargados durante esa misma sesión.

Notas de instalación:
    - Este Usuario reemplaza al de Django. En settings.py del proyecto debe
      declararse ANTES de la primera migración:
        AUTH_USER_MODEL = "<nombre_de_la_app>.Usuario"
    - Las "configuraciones" del rol Administrador (catálogo de categorías/ítems
      de antecedentes, parámetros generales del sistema, etc.) se gestionan con
      los mismos modelos de este archivo; la restricción de acceso por rol se
      aplica en la capa de vistas/permisos, usando las propiedades de Usuario.
"""

from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


# ---------------------------------------------------------------------------
# Modelo base abstracto
# ---------------------------------------------------------------------------
class ModeloBase(models.Model):
    """Marca de tiempo de auditoría reutilizada por el resto de los modelos."""

    creado_en = models.DateTimeField("Creado en", auto_now_add=True)
    actualizado_en = models.DateTimeField("Actualizado en", auto_now=True)

    class Meta:
        abstract = True


# ---------------------------------------------------------------------------
# 1. USUARIOS Y ROLES
# ---------------------------------------------------------------------------
class Usuario(AbstractUser):
    """
    Usuario del sistema con un rol único y excluyente que determina los
    módulos y acciones habilitadas dentro de "Cenit Salud".
    """

    class Rol(models.TextChoices):
        SECRETARIA = "SECRETARIA", "Secretaría"
        PROFESIONAL = "PROFESIONAL", "Profesional"
        ADMINISTRADOR = "ADMINISTRADOR", "Administrador"
        ADMIN_MEDICO = "ADMIN_MEDICO", "Admin Médico"

    rol = models.CharField(
        "Rol",
        max_length=20,
        choices=Rol.choices,
        default=Rol.SECRETARIA,
        help_text="Determina los módulos a los que el usuario puede acceder.",
    )
    matricula = models.CharField(
        "Matrícula profesional",
        max_length=30,
        blank=True,
        help_text="Aplica a Profesional y Admin Médico.",
    )
    especialidad = models.CharField("Especialidad", max_length=100, blank=True)
    telefono = models.CharField("Teléfono", max_length=30, blank=True)

    class Meta:
        verbose_name = "Usuario"
        verbose_name_plural = "Usuarios"
        ordering = ["first_name", "last_name"]

    def __str__(self):
        nombre_completo = self.get_full_name() or self.username
        return f"{nombre_completo} ({self.get_rol_display()})"

    # --- Helpers de permisos funcionales (uso en vistas / permissions.py) ---
    @property
    def puede_gestionar_pacientes(self):
        """Secretaría: ABM de pacientes. Admin Médico: acceso total."""
        return self.rol in (self.Rol.SECRETARIA, self.Rol.ADMIN_MEDICO)

    @property
    def puede_gestionar_clinica(self):
        """Profesional: consultas y estudios complementarios. Admin Médico: acceso total."""
        return self.rol in (self.Rol.PROFESIONAL, self.Rol.ADMIN_MEDICO)

    @property
    def puede_gestionar_configuracion(self):
        """Administrador: solo configuraciones del sistema. Admin Médico: acceso total."""
        return self.rol in (self.Rol.ADMINISTRADOR, self.Rol.ADMIN_MEDICO)

    @property
    def es_admin_medico(self):
        return self.rol == self.Rol.ADMIN_MEDICO


# ---------------------------------------------------------------------------
# 2. PACIENTES
# ---------------------------------------------------------------------------
class PacienteQuerySet(models.QuerySet):
    def activos(self):
        return self.filter(activo=True)

    def inactivos(self):
        return self.filter(activo=False)


class Paciente(ModeloBase):
    """Ficha de datos personales y de contacto. ABM gestionado principalmente por Secretaría."""

    class Sexo(models.TextChoices):
        MASCULINO = "M", "Masculino"
        FEMENINO = "F", "Femenino"
        OTRO = "X", "Otro / No especifica"

    nombre = models.CharField("Nombre", max_length=100)
    apellido = models.CharField("Apellido", max_length=100)
    dni = models.CharField("DNI", max_length=20, unique=True)
    fecha_nacimiento = models.DateField("Fecha de nacimiento")
    sexo = models.CharField("Sexo", max_length=1, choices=Sexo.choices, default=Sexo.OTRO)
    telefono = models.CharField("Teléfono", max_length=30, blank=True)
    email = models.EmailField("Email", blank=True)
    direccion = models.CharField("Dirección", max_length=255, blank=True)
    localidad = models.CharField("Localidad", max_length=100, blank=True)
    obra_social = models.CharField("Obra social", max_length=100, blank=True)
    numero_afiliado = models.CharField("Número de afiliado", max_length=50, blank=True)
    grupo_sanguineo = models.CharField("Grupo sanguíneo", max_length=5, blank=True)
    contacto_emergencia_nombre = models.CharField("Contacto de emergencia", max_length=150, blank=True)
    contacto_emergencia_telefono = models.CharField("Teléfono de emergencia", max_length=30, blank=True)
    observaciones = models.TextField("Observaciones generales", blank=True)
    activo = models.BooleanField(
        "Activo",
        default=True,
        help_text="Baja lógica del paciente: no se elimina físicamente el registro.",
    )
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Creado por",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pacientes_creados",
    )

    # Acceso directo a los ítems de antecedentes del paciente (además de AntecedentePaciente,
    # que conserva las observaciones). Al usar `through`, las altas/bajas deben hacerse creando
    # o eliminando instancias de AntecedentePaciente, no con .add()/.remove()/.set().
    antecedentes_items = models.ManyToManyField(
        "ItemAntecedente",
        through="AntecedentePaciente",
        through_fields=("paciente", "item"),
        related_name="pacientes",
        blank=True,
        verbose_name="Antecedentes",
    )

    objects = PacienteQuerySet.as_manager()

    class Meta:
        verbose_name = "Paciente"
        verbose_name_plural = "Pacientes"
        ordering = ["apellido", "nombre"]
        indexes = [models.Index(fields=["apellido", "nombre"])]

    def __str__(self):
        return f"{self.apellido}, {self.nombre} (DNI {self.dni})"

    @property
    def edad(self):
        hoy = timezone.now().date()
        años = hoy.year - self.fecha_nacimiento.year
        if (hoy.month, hoy.day) < (self.fecha_nacimiento.month, self.fecha_nacimiento.day):
            años -= 1
        return años


# ---------------------------------------------------------------------------
# 3. ANTECEDENTES MÉDICOS DINÁMICOS
# ---------------------------------------------------------------------------
class CategoriaAntecedente(ModeloBase):
    """Agrupador de antecedentes (ej.: Cardiovasculares, Respiratorios, Quirúrgicos)."""

    nombre = models.CharField("Nombre", max_length=100, unique=True)
    orden = models.PositiveIntegerField("Orden de visualización", default=0)
    activa = models.BooleanField("Activa", default=True)

    class Meta:
        verbose_name = "Categoría de antecedente"
        verbose_name_plural = "Categorías de antecedentes"
        ordering = ["orden", "nombre"]

    def __str__(self):
        return self.nombre


class ItemAntecedente(ModeloBase):
    """
    Ítem individual de antecedente (ej.: Hipertensión, Diabetes) dentro de una
    categoría. Se muestra en el frontend como botón toggle y puede darse de alta
    dinámicamente desde una consulta, quedando disponible para futuros pacientes.
    """

    categoria = models.ForeignKey(
        CategoriaAntecedente,
        verbose_name="Categoría",
        on_delete=models.PROTECT,
        related_name="items",
    )
    nombre = models.CharField("Nombre", max_length=150)
    activo = models.BooleanField(
        "Activo",
        default=True,
        help_text="Permite ocultar un ítem del selector sin perder el historial ya cargado.",
    )
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Creado por",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="items_antecedente_creados",
    )

    class Meta:
        verbose_name = "Ítem de antecedente"
        verbose_name_plural = "Ítems de antecedentes"
        ordering = ["categoria__orden", "nombre"]
        constraints = [
            models.UniqueConstraint(fields=["categoria", "nombre"], name="item_unico_por_categoria"),
        ]

    def __str__(self):
        return f"{self.categoria.nombre} · {self.nombre}"


class AntecedentePaciente(ModeloBase):
    """Tabla intermedia: vincula un Paciente con los ItemAntecedente que padece."""

    paciente = models.ForeignKey(
        Paciente, verbose_name="Paciente", on_delete=models.CASCADE, related_name="antecedentes",
    )
    item = models.ForeignKey(
        ItemAntecedente, verbose_name="Antecedente", on_delete=models.PROTECT, related_name="registros_pacientes",
    )
    observaciones = models.TextField("Observaciones", blank=True)
    consulta_carga = models.ForeignKey(
        "Consulta",
        verbose_name="Consulta en la que se cargó",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="antecedentes_cargados",
    )
    registrado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Registrado por",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="antecedentes_registrados",
    )

    class Meta:
        verbose_name = "Antecedente del paciente"
        verbose_name_plural = "Antecedentes del paciente"
        ordering = ["item__categoria__orden", "item__nombre"]
        constraints = [
            models.UniqueConstraint(fields=["paciente", "item"], name="antecedente_unico_por_paciente"),
        ]

    def __str__(self):
        return f"{self.paciente} — {self.item.nombre}"


# ---------------------------------------------------------------------------
# 4. ESTUDIOS COMPLEMENTARIOS
# ---------------------------------------------------------------------------
class EstudioComplementario(ModeloBase):
    """Estudio complementario (laboratorio, imágenes, etc.) asociado a un paciente y a una consulta."""

    class Categoria(models.TextChoices):
        LABORATORIO = "LABORATORIO", "Laboratorio"
        ELECTROCARDIOGRAMA = "ELECTROCARDIOGRAMA", "Electrocardiograma"
        RAYOS_X = "RAYOS_X", "Rayos X"
        ECOGRAFIA = "ECOGRAFIA", "Ecografía"
        DOPPLER = "DOPPLER", "Doppler"
        TOMOGRAFIA = "TOMOGRAFIA", "Tomografía"
        RESONANCIA = "RESONANCIA", "Resonancia"
        MAMOGRAFIA = "MAMOGRAFIA", "Mamografía"
        DENSITOMETRIA = "DENSITOMETRIA", "Densitometría"
        MEDICINA_NUCLEAR = "MEDICINA_NUCLEAR", "Medicina Nuclear"

    paciente = models.ForeignKey(
        Paciente, verbose_name="Paciente", on_delete=models.CASCADE, related_name="estudios_complementarios",
    )
    consulta = models.ForeignKey(
        "Consulta",
        verbose_name="Consulta asociada",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="estudios",
    )
    profesional_solicitante = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Médico solicitante",
        on_delete=models.PROTECT,
        related_name="estudios_solicitados",
        limit_choices_to={"rol__in": [Usuario.Rol.PROFESIONAL, Usuario.Rol.ADMIN_MEDICO]},
    )
    categoria = models.CharField("Categoría", max_length=30, choices=Categoria.choices)
    fecha_estudio = models.DateField("Fecha del estudio", default=timezone.now)
    archivo = models.FileField(
        "Archivo / imagen",
        upload_to="estudios_complementarios/%Y/%m/",
        blank=True,
        null=True,
        help_text="Documento o imagen del estudio (puede cargarse luego si aún no está disponible).",
    )
    resultado = models.TextField("Resultado / informe", blank=True)
    observaciones = models.TextField("Observaciones", blank=True)

    class Meta:
        verbose_name = "Estudio complementario"
        verbose_name_plural = "Estudios complementarios"
        ordering = ["-fecha_estudio"]
        indexes = [models.Index(fields=["paciente", "categoria"])]

    def __str__(self):
        return f"{self.get_categoria_display()} — {self.paciente} ({self.fecha_estudio:%d/%m/%Y})"


# ---------------------------------------------------------------------------
# 5. CONSULTAS (examen físico + evolución)
# ---------------------------------------------------------------------------
class Consulta(ModeloBase):
    """
    Registro de una consulta clínica: motivo, examen físico y evolución.
    Se vincula con los estudios complementarios (`estudios`) y los antecedentes
    (`antecedentes_cargados`) dados de alta durante esa misma sesión.
    """

    paciente = models.ForeignKey(
        Paciente, verbose_name="Paciente", on_delete=models.CASCADE, related_name="consultas",
    )
    profesional = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Profesional",
        on_delete=models.PROTECT,
        related_name="consultas_realizadas",
        limit_choices_to={"rol__in": [Usuario.Rol.PROFESIONAL, Usuario.Rol.ADMIN_MEDICO]},
    )
    fecha = models.DateTimeField("Fecha y hora", default=timezone.now)
    motivo_consulta = models.TextField("Motivo de consulta")

    # --- Examen físico ---
    peso_kg = models.DecimalField("Peso (kg)", max_digits=5, decimal_places=2, null=True, blank=True)
    talla_cm = models.DecimalField("Talla (cm)", max_digits=5, decimal_places=2, null=True, blank=True)
    tension_arterial_sistolica = models.PositiveSmallIntegerField(
        "TA sistólica (mmHg)", null=True, blank=True,
    )
    tension_arterial_diastolica = models.PositiveSmallIntegerField(
        "TA diastólica (mmHg)", null=True, blank=True,
    )
    frecuencia_cardiaca = models.PositiveSmallIntegerField("Frecuencia cardíaca (lpm)", null=True, blank=True)
    frecuencia_respiratoria = models.PositiveSmallIntegerField(
        "Frecuencia respiratoria (rpm)", null=True, blank=True,
    )
    temperatura = models.DecimalField("Temperatura (°C)", max_digits=4, decimal_places=1, null=True, blank=True)
    saturacion_oxigeno = models.PositiveSmallIntegerField(
        "Saturación de O2 (%)",
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    examen_fisico = models.TextField("Examen físico (descripción)", blank=True)

    # --- Evolución y cierre de la consulta ---
    evolucion = models.TextField("Evolución")
    diagnostico = models.TextField("Diagnóstico", blank=True)
    indicaciones = models.TextField("Indicaciones / tratamiento", blank=True)
    proximo_control = models.DateField("Próximo control", null=True, blank=True)

    class Meta:
        verbose_name = "Consulta"
        verbose_name_plural = "Consultas"
        ordering = ["-fecha"]
        indexes = [models.Index(fields=["paciente", "fecha"])]

    def __str__(self):
        return f"Consulta de {self.paciente} — {self.fecha:%d/%m/%Y %H:%M}"

    @property
    def imc(self):
        """Índice de Masa Corporal, calculado si hay peso y talla cargados en esta consulta."""
        if self.peso_kg and self.talla_cm:
            talla_m = self.talla_cm / Decimal("100")
            return round(self.peso_kg / (talla_m ** 2), 2)
        return None