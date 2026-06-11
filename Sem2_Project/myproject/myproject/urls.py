"""
URL configuration for myproject project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path,include
from SkillGapAnalyzer import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('', include('SkillGapAnalyzer.urls')),
    path('admin/', admin.site.urls),
    path('', views.homepage),
    path('signup/',views.signup),
    path('login/',views.login),
    path('dashboard',views.dashboard),
    path('forgot-password/',views.forgot_password),
    path('logout/', views.logout_view, name='logout'),
    path('upload-resume/',views.upload_resume),
    path('skill-gap/', views.skill_gap_analysis),
    path('career-recommendation/', views.career_recommendation),
    path('market-trends/', views.market_trends),
    path('learning-roadmap/', views.learning_roadmap, name='learning_roadmap'),
    path('roadmap/<int:role_id>/', views.role_roadmap, name='role_roadmap'),
    path('complete-course/<int:skill_id>/', views.complete_course),
    path('update-progress/<int:skill_id>/', views.update_progress),
   path('resume-form/', views.resume_form, name='resume_form'),
    path('resume/<int:user_id>/', views.generate_resume, name='generate_resume'),
    path('profile/', views.profile, name='profile'),
    path('delete-account/', views.delete_account, name='delete_account'),
    path('chatbot-page/', views.chatbot_page),   # 🔥 NEW PAGE
    path('chatbot-response/', views.chatbot_response),   # API
]


if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)