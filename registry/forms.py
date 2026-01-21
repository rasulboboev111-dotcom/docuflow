from django import forms
from .models import MobilePhone

class MobilePhoneForm(forms.ModelForm):
    class Meta:
        model = MobilePhone
        fields = [
            'device_name', 'serial_number', 'phone_number', 'status',
            'protocol_number', 'conclusion_date', 'company_name',
            'product_names', 'quantity', 'basis_documents', 'manufacturer',
            'lab_fee', 'lo_status', 'device_model', 'gost_parameters',
            'brand_samsung', 'brand_apple', 'brand_china', 'notes',
            'user' # Administrator might want to assign user immediately
        ]
        widgets = {
            'conclusion_date': forms.DateInput(attrs={'type': 'date'}),
            'product_names': forms.Textarea(attrs={'rows': 3}),
            'basis_documents': forms.Textarea(attrs={'rows': 3}),
            'gost_parameters': forms.Textarea(attrs={'rows': 3}),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Tailwind styling for all fields
        for field_name, field in self.fields.items():
            base_classes = "w-full bg-gray-50 dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg px-4 py-2.5 text-sm text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none transition-all placeholder-gray-400 dark:placeholder-gray-500"
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = "w-4 h-4 text-blue-600 bg-gray-100 border-gray-300 rounded focus:ring-blue-500 dark:focus:ring-blue-600 dark:ring-offset-gray-800 focus:ring-2 dark:bg-gray-700 dark:border-gray-600"
            else:
                field.widget.attrs['class'] = base_classes
