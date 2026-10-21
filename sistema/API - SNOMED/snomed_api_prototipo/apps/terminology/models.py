"""Prototipo de modelos Django para RF2 Snapshot.

No es una implementación lista para producción: verificar composición del paquete,
claves de importación, migraciones y política de releases antes de cargar datos.
"""
from django.db import models


class TerminologyRelease(models.Model):
    name = models.CharField(max_length=200, unique=True)
    effective_date = models.DateField()
    source = models.CharField(max_length=200)
    is_published = models.BooleanField(default=False)


class Concept(models.Model):
    release = models.ForeignKey(TerminologyRelease, on_delete=models.PROTECT)
    sctid = models.CharField(max_length=32)
    effective_time = models.DateField()
    active = models.BooleanField()
    module_id = models.CharField(max_length=32)
    definition_status_id = models.CharField(max_length=32)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['release', 'sctid'], name='uq_concept_release_sctid')]
        indexes = [models.Index(fields=['release', 'active'])]


class Description(models.Model):
    release = models.ForeignKey(TerminologyRelease, on_delete=models.PROTECT)
    description_id = models.CharField(max_length=32)
    concept = models.ForeignKey(Concept, on_delete=models.PROTECT, related_name='descriptions')
    effective_time = models.DateField()
    active = models.BooleanField()
    module_id = models.CharField(max_length=32)
    language_code = models.CharField(max_length=12)
    type_id = models.CharField(max_length=32)
    term = models.TextField()
    case_significance_id = models.CharField(max_length=32)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['release', 'description_id'], name='uq_description_release_id')]
        indexes = [models.Index(fields=['release', 'active']), models.Index(fields=['concept', 'active'])]


class LanguageRefsetMember(models.Model):
    release = models.ForeignKey(TerminologyRelease, on_delete=models.PROTECT)
    member_id = models.UUIDField()
    effective_time = models.DateField()
    active = models.BooleanField()
    module_id = models.CharField(max_length=32)
    refset_id = models.CharField(max_length=32)
    description = models.ForeignKey(Description, on_delete=models.PROTECT, related_name='language_memberships')
    acceptability_id = models.CharField(max_length=32)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['release', 'member_id'], name='uq_language_release_member')]
        indexes = [models.Index(fields=['release', 'refset_id', 'active'])]


class Relationship(models.Model):
    release = models.ForeignKey(TerminologyRelease, on_delete=models.PROTECT)
    relationship_id = models.CharField(max_length=32)
    effective_time = models.DateField()
    active = models.BooleanField()
    module_id = models.CharField(max_length=32)
    source = models.ForeignKey(Concept, on_delete=models.PROTECT, related_name='outgoing_relationships')
    destination = models.ForeignKey(Concept, on_delete=models.PROTECT, related_name='incoming_relationships')
    relationship_group = models.PositiveIntegerField()
    type_id = models.CharField(max_length=32)
    characteristic_type_id = models.CharField(max_length=32)
    modifier_id = models.CharField(max_length=32)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['release', 'relationship_id'], name='uq_relationship_release_id')]
        indexes = [models.Index(fields=['source', 'active'])]
