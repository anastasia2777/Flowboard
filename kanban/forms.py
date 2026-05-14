from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django import forms

from .models import CustomUser, Column, Task


CurrentUserModel = get_user_model()


class CustomUserCreationForm(forms.ModelForm):
    """Form for user registration with duplicate checks."""
    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={'placeholder': 'Enter password'})
    )

    password2 = forms.CharField(
        label='Confirm password',
        widget=forms.PasswordInput(attrs={'placeholder': 'Confirm password'})
    )

    class Meta:
        model = CustomUser
        fields = ['username', 'email']
        widgets = {
            'username': forms.TextInput(attrs={'placeholder': 'Enter username'}),
            'email': forms.EmailInput(attrs={'placeholder': 'Enter your email'})
        }

    def clean_username(self):
        username = self.cleaned_data.get('username').lower()
        if CurrentUserModel.objects.filter(username=username).exists():
            raise forms.ValidationError('This username is already taken.')
        return username

    def clean_email(self):
        email = self.cleaned_data.get('email').lower()
        if CurrentUserModel.objects.filter(email=email).exists():
            raise forms.ValidationError('This email is already taken.')
        return email

    def clean_password2(self):
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            raise ValidationError(
                'Passwords do not match.'
            )
        return password2

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')

        if password1:
            try:
                validate_password(password1, user=None)
            except ValidationError as e:
                raise ValidationError({'password1': e.messages})
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data.get('password1'))
        if commit:
            user.save()
        return user


class CustomLoginForm(forms.Form):
    email_or_username = forms.CharField(
        label='Email or username',
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter email or username'
        })
    )
    password = forms.CharField(label='Password', widget=forms.PasswordInput)


class ColumnForm(forms.ModelForm):
    class Meta:
        model = Column
        fields = ['title']


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['text']
