from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.user_login, name='login'),
    path('register/', views.user_register, name='register'),
    path('logout/', views.user_logout, name='logout'),
    
    # Dashboard and main features
    path('dashboard/', views.dashboard, name='dashboard'),
    path('menu/', views.menu_list, name='menu_list'),
    path('place-order/', views.place_order, name='place_order'),
    path('my-bookings/', views.my_bookings, name='my_bookings'),
    path('booking/<int:booking_id>/', views.booking_details, name='booking_details'),
    path('booking/<int:booking_id>/cancel/', views.cancel_booking, name='cancel_booking'),
    path('order-history/', views.order_history, name='order_history'),
    path('reports/', views.reports, name='reports'),
    
    # API endpoints
    path('api/available-tables/', views.get_available_tables, name='available_tables'),
    path('api/add-to-cart/', views.add_to_cart, name='add_to_cart'),
]