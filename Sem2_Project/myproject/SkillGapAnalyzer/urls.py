from django.urls import path
from . import views

urlpatterns = [

    path('', views.homepage, name='home'),

    path('signup/', views.signup, name='signup'),
    path('login/', views.login, name='login'),
    path('logout/', views.logout_view, name='logout'),

    path('dashboard/', views.dashboard, name='dashboard'),

    path('upload-resume/', views.upload_resume, name='upload_resume'),

    path('skill-gap/', views.skill_gap_analysis, name='skill_gap'),

    path('career-recommendation/', views.career_recommendation, name='career_recommendation'),

    path('learning-roadmap/', views.learning_roadmap, name='learning_roadmap'),

    # 🔥 MOST IMPORTANT (tuza error fix hoil)
    path('roadmap/<int:role_id>/', views.role_roadmap, name='role_roadmap'),

    path('market-trends/', views.market_trends, name='market_trends'),
    path('complete-course/<int:skill_id>/', views.complete_course),
    path('update-progress/<int:skill_id>/', views.update_progress),
     path('resume-form/', views.resume_form, name='resume_form'),
    path('resume/<int:user_id>/', views.generate_resume, name='generate_resume'),
    path('profile/', views.profile, name='profile'),
    path('delete-account/', views.delete_account, name='delete_account'),
     path('chatbot-page/', views.chatbot_page),   # 🔥 NEW PAGE
    path('chatbot-response/', views.chatbot_response),  # API
]