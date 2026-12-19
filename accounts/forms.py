from django import forms
from .models import Account

class RegistrationForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'placeholder': '••••••••',
            'class': 'block w-full pl-10 pr-10 py-2.5 text-sm text-on-surface bg-surface-container-low border border-outline-variant/50 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all duration-200',
            'id': 'password'
        })
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'placeholder': '••••••••',
            'class': 'block w-full pl-10 pr-10 py-2.5 text-sm text-on-surface bg-surface-container-low border border-outline-variant/50 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all duration-200',
            'id': 'confirm_password'
        })
    )

    class Meta:
        model = Account
        fields = ['first_name', 'last_name', 'phone', 'email', 'password']

    def __init__(self, *args, **kwargs):
        super(RegistrationForm, self).__init__(*args, **kwargs)
        self.fields['first_name'].widget.attrs['placeholder'] = 'John'
        self.fields['last_name'].widget.attrs['placeholder'] = 'Doe'
        self.fields['email'].widget.attrs['placeholder'] = 'name@example.com'
        self.fields['phone'].widget.attrs['placeholder'] = '+91 936888xxxx'
        
        for field in self.fields:
            if field not in ['password', 'confirm_password']:
                self.fields[field].widget.attrs['class'] = (
                    'block w-full pl-10 pr-4 py-2.5 text-sm text-on-surface bg-surface-container-low border border-outline-variant/50 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all duration-200'
                )

    def clean(self):
        cleaned_data = super(RegistrationForm, self).clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')

        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError("Passwords do not match!")