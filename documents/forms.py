from django import forms
from .models import Document, DocumentRegistry, DocumentTemplate

class DocumentCreateForm(forms.ModelForm):
    template = forms.ModelChoiceField(
        queryset=DocumentTemplate.objects.all(),
        required=False,
        label="Шаблонҳо",
        empty_label="Интихоби шаблон...",
        widget=forms.Select(attrs={
            'class': 'block w-full px-4 py-3 bg-gray-50 dark:bg-gray-800 text-gray-900 dark:text-gray-200 border border-gray-100 dark:border-gray-700 rounded-xl focus:ring-2 focus:ring-blue-500 outline-none transition-all'
        })
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['registry'].required = False
        self.fields['file'].required = False
        self.fields['priority'].required = False
        self.fields['doc_type'].required = False
        self.fields['title'].required = False

    class Meta:
        model = Document
        fields = ['registry', 'title', 'description', 'priority', 'doc_type', 'file', 'is_bih', 'no_qr', 'send_as_link']
        widgets = {
            'registry': forms.Select(attrs={
                'class': 'block w-full px-4 py-3 bg-gray-50 dark:bg-gray-800 text-gray-900 dark:text-gray-200 border border-gray-100 dark:border-gray-700 rounded-xl focus:ring-2 focus:ring-blue-500 outline-none transition-all'
            }),
            'title': forms.TextInput(attrs={
                'class': 'block w-full px-4 py-3 bg-gray-50 dark:bg-gray-800 text-gray-900 dark:text-gray-200 border border-gray-100 dark:border-gray-700 rounded-xl focus:ring-2 focus:ring-blue-500 outline-none transition-all placeholder-gray-300',
                'placeholder': 'Номи ҳуҷҷатро ворид кунед...'
            }),
            'description': forms.Textarea(attrs={
                'class': 'block w-full px-4 py-3 bg-gray-50 dark:bg-gray-800 text-gray-900 dark:text-gray-200 border border-gray-100 dark:border-gray-700 rounded-xl focus:ring-2 focus:ring-blue-500 outline-none transition-all placeholder-gray-300 h-32',
                'placeholder': 'Маълумоти мухтасар...'
            }),
            'doc_type': forms.Select(attrs={
                'class': 'block w-full px-4 py-3 bg-gray-50 dark:bg-gray-800 text-gray-900 dark:text-gray-200 border border-gray-100 dark:border-gray-700 rounded-xl focus:ring-2 focus:ring-blue-500 outline-none transition-all'
            }),
            'priority': forms.Select(attrs={
                'class': 'block w-full px-4 py-3 bg-gray-50 dark:bg-gray-800 text-gray-900 dark:text-gray-200 border border-gray-100 dark:border-gray-700 rounded-xl focus:ring-2 focus:ring-blue-500 outline-none transition-all'
            }),
            'file': forms.FileInput(attrs={
                'class': 'hidden',
                'id': 'file-input'
            }),
            'is_bih': forms.CheckboxInput(attrs={'class': 'checkbox'}),
            'no_qr': forms.CheckboxInput(attrs={'class': 'checkbox'}),
            'send_as_link': forms.CheckboxInput(attrs={'class': 'checkbox'}),
        }
