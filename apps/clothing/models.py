import uuid

from django.db import models


class ClothingItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner_key = models.CharField(max_length=100, db_index=True)
    name = models.CharField(max_length=120)
    category = models.CharField(max_length=40)
    subcategory = models.CharField(max_length=40, blank=True)
    primary_color = models.CharField(max_length=30)
    secondary_color = models.CharField(max_length=30, blank=True)
    brand = models.CharField(max_length=100, blank=True)
    size = models.CharField(max_length=40, blank=True)
    material = models.CharField(max_length=80, blank=True)
    purchase_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default='LKR')
    purchase_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    style = models.CharField(max_length=40, blank=True)
    occasion = models.CharField(max_length=40, blank=True)
    image = models.BinaryField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    # Current garment state, independent of the wear history.
    favourite = models.BooleanField(default=False)
    in_laundry = models.BooleanField(default=False)


class WearEvent(models.Model):
    item = models.ForeignKey(ClothingItem, on_delete=models.CASCADE, related_name='wear_events')
    date = models.DateField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date']
        constraints = [models.UniqueConstraint(fields=['item', 'date'], name='wearly_unique_daily_wear')]


class Collection(models.Model):
    owner_key = models.CharField(max_length=100, db_index=True)
    name = models.CharField(max_length=80)
    items = models.ManyToManyField(ClothingItem, related_name='collections', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name', 'pk']
        constraints = [models.UniqueConstraint(fields=['owner_key', 'name'], name='wearly_unique_collection')]


class Outfit(models.Model):
    owner_key = models.CharField(max_length=100, db_index=True)
    name = models.CharField(max_length=100)
    items = models.ManyToManyField(ClothingItem, related_name='outfits')
    occasion = models.CharField(max_length=40, blank=True)
    style = models.CharField(max_length=40, blank=True)
    weather = models.CharField(max_length=20, blank=True)
    favourite = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-pk']


class OutfitPlan(models.Model):
    outfit = models.ForeignKey(Outfit, on_delete=models.CASCADE, related_name='plans')
    date = models.DateField(db_index=True)
    worn = models.BooleanField(default=False)

    class Meta:
        ordering = ['date', 'pk']
        constraints = [models.UniqueConstraint(fields=['outfit', 'date'], name='wearly_unique_outfit_day')]


class CharacterSelection(models.Model):
    owner_key = models.CharField(max_length=100, unique=True)
    outfit = models.ForeignKey(Outfit, null=True, on_delete=models.SET_NULL, related_name='character_selections')
    updated_at = models.DateTimeField(auto_now=True)


class PersonalProfile(models.Model):
    owner_key = models.CharField(max_length=100, unique=True)
    display_name = models.CharField(max_length=60, blank=True)
    username = models.CharField(max_length=30, blank=True)
    bio = models.CharField(max_length=180, blank=True)
    studio_state = models.JSONField(default=dict, blank=True)
    skin = models.CharField(max_length=20, default='warm')
    hair_color = models.CharField(max_length=20, default='black')
    hair_style = models.CharField(max_length=20, default='waves')
    face = models.CharField(max_length=20, default='oval')
    eyes = models.CharField(max_length=20, default='brown')
    beard = models.CharField(max_length=20, default='none')
    glasses = models.CharField(max_length=20, default='none')
    eye_shape = models.CharField(max_length=20, default='natural')
    mouth = models.CharField(max_length=20, default='smile')
    headphones = models.CharField(max_length=3, default='off')
    currency = models.CharField(max_length=3, default='LKR')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class AccountRecovery(models.Model):
    user = models.OneToOneField("auth.User", on_delete=models.CASCADE)
    code_hash = models.CharField(max_length=256)
