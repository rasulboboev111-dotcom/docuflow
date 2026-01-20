from django import forms
from .models import Document

class DocumentCreateForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = ['title', 'sender', 'priority', 'doc_type', 'file']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'block w-full px-4 py-3 bg-gray-50 border border-gray-100 rounded-xl focus:ring-2 focus:ring-blue-500 outline-none transition-all placeholder-gray-300',
                'placeholder': 'Номи ҳуҷҷатро ворид кунед...'
            }),
            'doc_type': forms.Select(attrs={
                'class': 'block w-full px-4 py-3 bg-gray-50 border border-gray-100 rounded-xl focus:ring-2 focus:ring-blue-500 outline-none transition-all'
            }),
            'file': forms.FileInput(attrs={
                'class': 'block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100 cursor-pointer'
            }),
        }
