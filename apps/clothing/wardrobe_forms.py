from django import forms

from .catalog import CATEGORIES, COLORS
from .models import ClothingItem

# Keep the original catalogue valid for items added before this update.
MEN_TYPES = {
    'Tops': ['T-shirt', 'Shirt', 'Polo shirt', 'Tank top', 'Sweater', 'Hoodie'],
    'Bottoms': ['Jeans', 'Trousers', 'Shorts', 'Joggers'],
    'Outerwear': ['Jacket', 'Coat', 'Blazer', 'Cardigan', 'Vest'],
    'Footwear': ['Sneakers', 'Boots', 'Sandals', 'Loafers', 'Formal shoes'],
    'Accessories': ['Hat', 'Cap', 'Belt', 'Watch', 'Scarf', 'Sunglasses', 'Jewellery', 'Tie'],
    'Bags': ['Backpack', 'Tote bag', 'Shoulder bag'],
    'Dresses & One-pieces': ['Suit', 'Traditional garment'],
    'Other': ['Other'],
}


class WardrobeEditForm(forms.ModelForm):
    class Meta:
        model = ClothingItem
        fields = ['name', 'category', 'subcategory', 'brand', 'size', 'primary_color', 'secondary_color', 'purchase_price', 'currency', 'material', 'purchase_date', 'notes']
        widgets = {'purchase_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'), 'notes': forms.Textarea(attrs={'rows': 3}), 'purchase_price': forms.NumberInput(attrs={'min': '0', 'step': '0.01'})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].widget = forms.Select(choices=[(key, 'Formal & traditional' if key == 'Dresses & One-pieces' else key) for key in CATEGORIES])
        self.fields['subcategory'].widget = forms.Select(choices=[('', 'Choose type')] + [(value, value) for values in CATEGORIES.values() for value in values])
        for name in ('primary_color', 'secondary_color'):
            self.fields[name].widget = forms.Select(choices=[('', 'Select colour')] + [(value, value) for value in COLORS])
        self.fields['currency'].widget = forms.Select(choices=[(value, value) for value in ('LKR', 'USD', 'GBP', 'EUR', 'INR', 'AUD', 'CAD')])
        self.fields['name'].label = 'Clothing name'
        self.fields['subcategory'].label = 'Clothing type'
        self.fields['primary_color'].label = 'Primary colour'
        self.fields['secondary_color'].label = 'Secondary colour'

    def clean(self):
        data = super().clean()
        if data.get('category') not in CATEGORIES:
            self.add_error('category', 'Select a category.')
        elif data.get('subcategory') not in CATEGORIES[data['category']]:
            self.add_error('subcategory', 'Select a type from this category.')
        for name in ('primary_color', 'secondary_color'):
            if data.get(name) and data[name] not in COLORS:
                self.add_error(name, 'Select a valid colour.')
        if data.get('currency') not in ('LKR', 'USD', 'GBP', 'EUR', 'INR', 'AUD', 'CAD'):
            self.add_error('currency', 'Select a currency.')
        if data.get('purchase_price') is not None and data['purchase_price'] < 0:
            self.add_error('purchase_price', 'Enter a positive price or zero.')
        return data
