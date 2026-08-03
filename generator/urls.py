from django.urls import path
from . import views

urlpatterns = [
    path('',                                     views.dashboard,           name='dashboard_root'),
    path('login/',                               views.login_view,          name='login'),
    path('logout/',                              views.logout_view,         name='logout'),
    path('register/',                            views.register_view,       name='register'),
    path('dashboard/',                           views.dashboard,           name='dashboard'),
    path('syllabus/upload/',                     views.upload_syllabus,     name='upload_syllabus'),
    path('syllabus/<int:pk>/',                   views.syllabus_detail,     name='syllabus_detail'),
    path('syllabus/<int:pk>/delete/',            views.delete_syllabus,     name='delete_syllabus'),
    path('syllabus/<int:syllabus_pk>/generate/', views.generate_paper_view, name='generate_paper'),
    path('unit/<int:unit_pk>/edit/',             views.edit_unit_topics,    name='edit_unit_topics'),
    path('paper/<int:pk>/preview/',              views.paper_preview,       name='paper_preview'),
    path('paper/<int:pk>/download/',             views.download_pdf,        name='download_pdf'),
    path('paper/<int:pk>/delete/',               views.delete_paper,        name='delete_paper'),
    path('papers/',                              views.all_papers,          name='all_papers'),
]