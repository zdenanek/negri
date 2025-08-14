from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from blog.views import HomePageView

urlpatterns = [
    path('admin/', admin.site.urls),
#    path('', TemplateView.as_view(template_name="homepage.html"), name='home'),
    path('', HomePageView.as_view(), name='home'),
    path('core/', include('core.urls')),
    path('rental/', include('rental.urls')),
    path('forum/', include('forum.urls')),
    path('auth/', include('authentication.urls')),
    path('blog/', include('blog.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

