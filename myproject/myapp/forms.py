from django import forms
from django.contrib.auth.password_validation import validate_password
from .models import CustomUser, Task


class UserCreateForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Enter password'}),
        required=True,
        help_text="Password must meet standard security rules."
    )
    password_confirm = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm password'}),
        required=True,
        label="Confirm Password"
    )

    class Meta:
        model = CustomUser
        fields = ['username', 'email', 'first_name', 'last_name', 'role', 'assigned_admin']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'user@example.com'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'}),
            'role': forms.Select(attrs={'class': 'form-select'}),
            'assigned_admin': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['assigned_admin'].queryset = CustomUser.objects.filter(role='admin', is_active=True)
        self.fields['assigned_admin'].required = False
        self.fields['assigned_admin'].empty_label = "-- Select Admin (Optional) --"

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        password_confirm = cleaned_data.get('password_confirm')
        role = cleaned_data.get('role')
        assigned_admin = cleaned_data.get('assigned_admin')

        if password and password_confirm:
            if password != password_confirm:
                self.add_error('password_confirm', "Passwords do not match.")
            else:
                validate_password(password)

        if role == 'admin' and assigned_admin:
            self.add_error('assigned_admin', "An Admin cannot be assigned to another Admin.")

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
        return user


class UserEditForm(forms.ModelForm):
    new_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Leave blank to keep existing password'}),
        required=False,
        label="New Password (optional)",
        help_text="Leave blank if you do not want to change the password."
    )

    class Meta:
        model = CustomUser
        fields = ['username', 'email', 'first_name', 'last_name', 'role', 'assigned_admin', 'is_active']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'role': forms.Select(attrs={'class': 'form-select'}),
            'assigned_admin': forms.Select(attrs={'class': 'form-select'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['assigned_admin'].queryset = CustomUser.objects.filter(role='admin', is_active=True).exclude(id=self.instance.id if self.instance.pk else None)
        self.fields['assigned_admin'].required = False
        self.fields['assigned_admin'].empty_label = "-- No Assigned Admin --"

    def clean(self):
        cleaned_data = super().clean()
        new_password = cleaned_data.get('new_password')
        role = cleaned_data.get('role')
        assigned_admin = cleaned_data.get('assigned_admin')

        if new_password:
            validate_password(new_password, self.instance)

        if role == 'admin' and assigned_admin:
            self.add_error('assigned_admin', "An Admin cannot be assigned to another Admin.")

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        new_password = self.cleaned_data.get('new_password')
        if new_password:
            user.set_password(new_password)
        if commit:
            user.save()
        return user


class UserSignUpForm(forms.ModelForm):
    """Public self-registration form restricted strictly to regular 'user' accounts."""
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'you@example.com'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Create a strong password'}),
        required=True,
        help_text="At least 6 characters; cannot be too common or numeric."
    )
    password_confirm = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm your password'}),
        required=True,
        label="Confirm Password"
    )

    class Meta:
        model = CustomUser
        fields = ['username', 'email', 'first_name', 'last_name', 'department']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Choose a username'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last name'}),
            'department': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Department (optional)'}),
        }

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip()
        if CustomUser.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email address already exists.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        password_confirm = cleaned_data.get('password_confirm')

        if password and password_confirm:
            if password != password_confirm:
                self.add_error('password_confirm', "Passwords do not match.")
            else:
                temp_user = CustomUser(
                    username=cleaned_data.get('username', ''),
                    email=cleaned_data.get('email', ''),
                    first_name=cleaned_data.get('first_name', ''),
                    last_name=cleaned_data.get('last_name', ''),
                )
                try:
                    validate_password(password, user=temp_user)
                except forms.ValidationError as exc:
                    self.add_error('password', exc)

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = 'user'
        user.is_staff = False
        user.is_superuser = False
        user.is_active = True
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
        return user


# Backwards compatibility alias for UserForm
UserForm = UserCreateForm


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ['username', 'first_name', 'last_name', 'email']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email Address'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._original_username = self.instance.username if self.instance and self.instance.pk else None
        if self.instance and self.instance.pk and self.instance.username_changed:
            self.fields['username'].disabled = True
            self.fields['username'].widget.attrs['class'] = 'form-control profile-readonly-input'

    def save(self, commit=True):
        user = super().save(commit=False)
        if not user.username_changed and self._original_username and user.username != self._original_username:
            user.username_changed = True
        if commit:
            user.save()
        return user


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['title', 'description', 'assigned_to', 'due_date', 'status']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Task Title'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Task Description'}),
            'due_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, current_user=None, assigned_users=None, **kwargs):
        super().__init__(*args, **kwargs)
        if assigned_users is not None:
            self.fields['assigned_to'].queryset = assigned_users
        elif current_user is not None:
            if current_user.role == 'superadmin' or current_user.is_superuser:
                self.fields['assigned_to'].queryset = CustomUser.objects.filter(is_active=True).exclude(role='superadmin')
            elif current_user.role == 'admin':
                self.fields['assigned_to'].queryset = current_user.assigned_users.filter(is_active=True)
            else:
                self.fields['assigned_to'].queryset = CustomUser.objects.filter(id=current_user.id)
        else:
            self.fields['assigned_to'].queryset = CustomUser.objects.filter(is_active=True)
        self.fields['assigned_to'].widget.attrs.update({'class': 'form-select'})
        self.fields['assigned_to'].empty_label = "-- Select Assignee --"


class TaskCompletionForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['completion_report', 'worked_hours']
        widgets = {
            'completion_report': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Provide a detailed report of the work completed...'
            }),
            'worked_hours': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.1',
                'min': '0.1',
                'placeholder': 'e.g. 3.5'
            }),
        }

    def clean_completion_report(self):
        report = self.cleaned_data.get('completion_report', '').strip()
        if not report:
            raise forms.ValidationError("Completion report is required.")
        if len(report) < 10:
            raise forms.ValidationError("Please provide a more detailed completion report (at least 10 characters).")
        return report

    def clean_worked_hours(self):
        hours = self.cleaned_data.get('worked_hours')
        if hours is None or hours <= 0:
            raise forms.ValidationError("Worked hours must be greater than 0.")
        return hours
