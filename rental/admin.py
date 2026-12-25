from django.contrib import admin

from .models import Bike, Equipment, Loan, Part, UserProfile

admin.site.register(Bike)
admin.site.register(Equipment)
admin.site.register(Part)
admin.site.register(UserProfile)


@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = ("item_name", "borrower", "start", "end", "status")
    list_filter = ("status",)
    fields = ("item_name", "borrower", "start", "end", "note", "status", "returned_on")
    readonly_fields = ("item_name",)

    def has_add_permission(self, request):
        # Výpůjčka vzniká na webu z karty věci
        return False

    @admin.display(description="věc")
    def item_name(self, obj):
        return obj.item.display_name
