from django.contrib import admin
from .models import Bike, Equipment, Part, UserProfile

# Register your models here.
admin.site.register(Bike)
admin.site.register(Equipment)
admin.site.register(Part)
admin.site.register(UserProfile)
