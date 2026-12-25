from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from .models import Invitation, PasswordChangeRequired

admin.site.unregister(User)


@admin.register(User)
class ClubUserAdmin(UserAdmin):
    readonly_fields = ("password_link",)

    def get_queryset(self, request):
        self.request = request
        return super().get_queryset(request)

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        # S odkazem se dá převzít účet, proto ho vidí jen superuživatel
        if obj and request.user.is_superuser:
            fieldsets = [fieldsets[0], ("Zapomenuté heslo", {
                "fields": ("password_link",),
                "description": "Pošli odkaz jen tomu, komu účet patří. Platí tři dny a jen jednou.",
            }), *fieldsets[1:]]
        return fieldsets

    @admin.display(description="odkaz pro nové heslo")
    def password_link(self, obj):
        if not obj.is_active:
            return "Účet není aktivní."
        uid = urlsafe_base64_encode(force_bytes(obj.pk))
        path = reverse("password-reset", args=[uid, default_token_generator.make_token(obj)])
        return self.request.build_absolute_uri(path)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not change:
            PasswordChangeRequired.objects.get_or_create(user=obj)

    def user_change_password(self, request, id, form_url=""):
        before = User.objects.filter(pk=id).values_list("password", flat=True).first()
        response = super().user_change_password(request, id, form_url)
        user = User.objects.filter(pk=id).first()
        # Heslo nastavené někomu jinému je jen dočasné
        if user and user.password != before and user != request.user:
            PasswordChangeRequired.objects.get_or_create(user=user)
        return response


@admin.register(Invitation)
class InvitationAdmin(admin.ModelAdmin):
    list_display = ("note", "link", "is_valid", "expires_at", "used_by")
    fields = ("note", "expires_at", "link", "used_by", "used_at")
    readonly_fields = ("link", "used_by", "used_at")

    def get_queryset(self, request):
        self.request = request
        return super().get_queryset(request)

    @admin.display(description="odkaz k poslání")
    def link(self, obj):
        if not obj.pk:
            return "Odkaz se ukáže po uložení."
        return self.request.build_absolute_uri(obj.get_absolute_url())

    @admin.display(description="platná", boolean=True)
    def is_valid(self, obj):
        return obj.is_valid
