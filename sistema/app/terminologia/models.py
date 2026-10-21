from django.db import models
from django.contrib.postgres.indexes import GinIndex


class TerminologyRelease(models.Model):
    name = models.CharField(max_length=200, unique=True)
    effective_date = models.DateField()
    source = models.CharField(max_length=200)
    is_published = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Lanzamiento de terminología"
        verbose_name_plural = "Lanzamientos de terminología"

    def __str__(self):
        return f"{self.name} ({self.effective_date})"


class Concept(models.Model):
    release = models.ForeignKey(TerminologyRelease, on_delete=models.PROTECT)
    sctid = models.CharField(max_length=32)
    effective_time = models.DateField()
    active = models.BooleanField()
    module_id = models.CharField(max_length=32)
    definition_status_id = models.CharField(max_length=32)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["release", "sctid"], name="uq_concept_release_sctid")
        ]
        indexes = [
            models.Index(fields=["release", "active"]),
        ]
        verbose_name = "Concepto"
        verbose_name_plural = "Conceptos"

    def __str__(self):
        return f"{self.sctid}"


class Description(models.Model):
    release = models.ForeignKey(TerminologyRelease, on_delete=models.PROTECT)
    description_id = models.CharField(max_length=32)
    concept = models.ForeignKey(Concept, on_delete=models.PROTECT, related_name="descriptions")
    effective_time = models.DateField()
    active = models.BooleanField()
    module_id = models.CharField(max_length=32)
    language_code = models.CharField(max_length=12)
    type_id = models.CharField(max_length=32)
    term = models.TextField()
    term_normalized = models.TextField(db_index=False)
    case_significance_id = models.CharField(max_length=32)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["release", "description_id"], name="uq_description_release_id")
        ]
        indexes = [
            models.Index(fields=["release", "active"]),
            models.Index(fields=["concept", "active"]),
            GinIndex(
                fields=["term_normalized"],
                name="desc_term_gin",
                opclasses=["gin_trgm_ops"],
            ),
        ]
        verbose_name = "Descripción"
        verbose_name_plural = "Descripciones"

    def __str__(self):
        return f"{self.description_id} - {self.term[:100]}"


class LanguageRefsetMember(models.Model):
    release = models.ForeignKey(TerminologyRelease, on_delete=models.PROTECT)
    member_id = models.UUIDField()
    effective_time = models.DateField()
    active = models.BooleanField()
    module_id = models.CharField(max_length=32)
    refset_id = models.CharField(max_length=32)
    description = models.ForeignKey(Description, on_delete=models.PROTECT, related_name="language_memberships")
    acceptability_id = models.CharField(max_length=32)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["release", "member_id"], name="uq_language_release_member")
        ]
        indexes = [
            models.Index(fields=["release", "refset_id", "active"]),
        ]
        verbose_name = "Miembro de refset de lenguaje"
        verbose_name_plural = "Miembros de refset de lenguaje"


class Relationship(models.Model):
    release = models.ForeignKey(TerminologyRelease, on_delete=models.PROTECT)
    relationship_id = models.CharField(max_length=32)
    effective_time = models.DateField()
    active = models.BooleanField()
    module_id = models.CharField(max_length=32)
    source = models.ForeignKey(Concept, on_delete=models.PROTECT, related_name="outgoing_relationships")
    destination = models.ForeignKey(Concept, on_delete=models.PROTECT, related_name="incoming_relationships")
    relationship_group = models.PositiveIntegerField()
    type_id = models.CharField(max_length=32)
    characteristic_type_id = models.CharField(max_length=32)
    modifier_id = models.CharField(max_length=32)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["release", "relationship_id"], name="uq_relationship_release_id")
        ]
        indexes = [
            models.Index(fields=["source", "active"]),
        ]
        verbose_name = "Relación"
        verbose_name_plural = "Relaciones"
