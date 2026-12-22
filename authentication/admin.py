from django.contrib import admin

from .models import Invitation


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
