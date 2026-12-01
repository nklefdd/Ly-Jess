import re

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError

from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import User


def normalize_phone(value):
    """Приводить номер до формату +380XXXXXXXXX: 050 123 45 67 -> +380501234567."""
    digits = re.sub(r"\D", "", value or "")
    if len(digits) == 10 and digits.startswith("0"):
        digits = "38" + digits
    if len(digits) == 12 and digits.startswith("380"):
        return "+" + digits
    raise serializers.ValidationError("Вкажіть номер у форматі +380XXXXXXXXX.")


def make_username(phone):
    """Технічне ім'я користувача з телефону: +380501234567 -> user380501234567."""
    base = "user" + re.sub(r"\D", "", phone)
    username, number = base, 1
    while User.objects.filter(username__iexact=username).exists():
        number += 1
        username = f"{base}-{number}"
    return username


def check_phone_free(phone, instance=None):
    others = User.objects.filter(phone=phone)
    if instance is not None:
        others = others.exclude(pk=instance.pk)
    if others.exists():
        raise serializers.ValidationError("Користувач з таким номером вже існує.")


def clean_email(value, instance=None):
    """Email необов'язковий; якщо вказаний - унікальний без урахування регістру."""
    value = (value or "").strip().lower()
    if not value:
        return None
    others = User.objects.filter(email__iexact=value)
    if instance is not None:
        others = others.exclude(pk=instance.pk)
    if others.exists():
        raise serializers.ValidationError("Користувач з таким email вже існує.")
    return value


class UserSerializer(serializers.ModelSerializer):
    role = serializers.CharField(read_only=True)
    phone = serializers.CharField(max_length=20)
    email = serializers.EmailField(required=False, allow_blank=True, allow_null=True)

    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email", "phone", "role"]
        read_only_fields = ["id", "username"]
        extra_kwargs = {"first_name": {"allow_blank": False}}

    def validate_phone(self, value):
        phone = normalize_phone(value)
        check_phone_free(phone, self.instance)
        return phone

    def validate_email(self, value):
        return clean_email(value, self.instance)


class RegisterSerializer(serializers.ModelSerializer):
    phone = serializers.CharField(max_length=20)
    email = serializers.EmailField(required=False, allow_blank=True, allow_null=True)
    password = serializers.CharField(
        min_length=8, max_length=128, write_only=True, trim_whitespace=False
    )
    password_confirmation = serializers.CharField(
        max_length=128, write_only=True, trim_whitespace=False
    )

    class Meta:
        model = User
        fields = [
            "username", "first_name", "last_name", "phone", "email",
            "password", "password_confirmation",
        ]
        extra_kwargs = {
            "username": {"required": False},
            "first_name": {"required": True, "allow_blank": False},
        }

    def validate_phone(self, value):
        phone = normalize_phone(value)
        check_phone_free(phone)
        return phone

    def validate_email(self, value):
        return clean_email(value)

    def validate(self, data):
        if data["password"] != data["password_confirmation"]:
            raise serializers.ValidationError(
                {"password_confirmation": ["Паролі не збігаються."]}
            )
        candidate = User(
            username=data.get("username", ""), email=data.get("email"), phone=data["phone"],
            first_name=data["first_name"], last_name=data.get("last_name", ""),
        )
        try:
            validate_password(data["password"], user=candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)})
        return data

    def create(self, validated_data):
        validated_data.pop("password_confirmation")
        if not validated_data.get("username"):
            validated_data["username"] = make_username(validated_data["phone"])
        return User.objects.create_user(**validated_data)


class LoginSerializer(TokenObtainPairSerializer):
    """Вхід за телефоном і паролем. Старий вхід за username чи email теж працює."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields[self.username_field].required = False
        self.fields["phone"] = serializers.CharField(required=False, write_only=True)
        self.fields["email"] = serializers.EmailField(required=False, write_only=True)

    def find_user(self, phone, email):
        if phone:
            try:
                return User.objects.filter(phone=normalize_phone(phone)).first()
            except serializers.ValidationError:
                return None
        return User.objects.filter(email__iexact=email).first()

    def validate(self, attrs):
        phone = attrs.pop("phone", None)
        email = attrs.pop("email", None)
        if not attrs.get(self.username_field):
            if not phone and not email:
                raise serializers.ValidationError({"phone": ["Вкажіть номер телефону."]})
            user = self.find_user(phone, email)
            # Якщо користувача не знайдено, автентифікація просто не пройде (401).
            attrs[self.username_field] = user.username if user else (phone or email)
        return super().validate(attrs)


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(max_length=128, trim_whitespace=False)
    new_password = serializers.CharField(min_length=8, max_length=128, trim_whitespace=False)
    new_password_confirmation = serializers.CharField(max_length=128, trim_whitespace=False)

    def validate_old_password(self, value):
        if not self.context["user"].check_password(value):
            raise serializers.ValidationError("Поточний пароль неправильний.")
        return value

    def validate(self, data):
        if data["new_password"] != data["new_password_confirmation"]:
            raise serializers.ValidationError(
                {"new_password_confirmation": ["Паролі не збігаються."]}
            )
        if data["new_password"] == data["old_password"]:
            raise serializers.ValidationError(
                {"new_password": ["Новий пароль має відрізнятися від поточного."]}
            )
        try:
            validate_password(data["new_password"], user=self.context["user"])
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"new_password": list(exc.messages)})
        return data

    def save(self):
        user = self.context["user"]
        user.set_password(self.validated_data["new_password"])
        user.save(update_fields=["password"])
        return user


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class AdminUserSerializer(serializers.ModelSerializer):
    """Дані користувача для адміністратора: можна змінити роль та активність."""

    role = serializers.ChoiceField(choices=["user", "admin"], required=False)

    class Meta:
        model = User
        fields = [
            "id", "username", "first_name", "last_name", "email", "phone",
            "role", "is_active", "date_joined",
        ]
        read_only_fields = [
            "id", "username", "first_name", "last_name", "email", "phone", "date_joined",
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["role"] = instance.role
        return data

    def update(self, instance, validated_data):
        role = validated_data.pop("role", None)
        if role is not None:
            instance.is_staff = role == "admin"
        return super().update(instance, validated_data)
