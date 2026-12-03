from django import forms

from .ai import OCCASIONS, STYLES
from .catalog import CATEGORIES, COLORS
from .models import ClothingItem


class ClothingForm(forms.ModelForm):
    class Meta:
        model = ClothingItem
        fields = ['name', 'category', 'subcategory', 'primary_color', 'secondary_color', 'brand', 'size', 'purchase_price', 'currency', 'style', 'occasion']

    def clean(self):
        data = super().clean()
        category = data.get('category')
        subtype = data.get('subcategory')
        if category not in CATEGORIES:
            self.add_error('category', 'Choose a category.')
        elif not subtype or subtype not in CATEGORIES[category]:
            self.add_error('subcategory', 'Choose a clothing type.')
        for field in ('primary_color', 'secondary_color'):
            value = data.get(field)
            if value and value not in COLORS:
                self.add_error(field, 'Choose a colour.')
        price = data.get('purchase_price')
        if price is not None and price < 0:
            self.add_error('purchase_price', 'Enter zero or a positive amount.')
        if data.get('currency') not in ('LKR', 'USD', 'GBP', 'EUR', 'INR', 'AUD', 'CAD'):
            self.add_error('currency', 'Choose a currency.')
        for field, allowed in [('style', STYLES), ('occasion', OCCASIONS)]:
            if data.get(field) and data[field] not in allowed:
                self.add_error(field, 'Choose a valid option.')
        return data
