from django.contrib import admin
from django.utils.html import format_html
from .models import Category, MenuItem, Table, Booking, Order, OrderItem, Payment

class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'menu_items_count', 'created_at']
    list_filter = ['created_at']
    search_fields = ['name']
    readonly_fields = ['created_at']
    
    def menu_items_count(self, obj):
        return obj.menu_items.count()
    menu_items_count.short_description = 'Menu Items'

class MenuItemAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'price', 'is_available', 'created_at']
    list_filter = ['category', 'is_available', 'created_at']
    search_fields = ['name', 'description']
    list_editable = ['price', 'is_available']
    readonly_fields = ['created_at']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('category')

class TableAdmin(admin.ModelAdmin):
    list_display = ['number', 'capacity', 'table_type', 'is_available']
    list_filter = ['table_type', 'is_available']
    list_editable = ['is_available']
    search_fields = ['number']

class BookingAdmin(admin.ModelAdmin):
    list_display = ['id', 'customer', 'table', 'booking_date', 'booking_time', 'status', 'created_at']
    list_filter = ['status', 'booking_date', 'created_at']
    search_fields = ['customer__username', 'table__number']
    readonly_fields = ['created_at', 'updated_at']
    list_editable = ['status']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('customer', 'table')

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 1
    readonly_fields = ['get_total']
    
    def get_total(self, obj):
        return f"Ksh{obj.get_total()}"
    get_total.short_description = 'Total'

class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'customer', 'total_amount', 'status', 'order_date', 'item_count']
    list_filter = ['status', 'order_date']  # Removed is_takeaway since it doesn't exist yet
    search_fields = ['customer__username', 'id']
    readonly_fields = ['order_date']
    list_editable = ['status']
    inlines = [OrderItemInline]
    
    def item_count(self, obj):
        return obj.items.count()
    item_count.short_description = 'Items'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('customer', 'booking')

class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['order', 'menu_item', 'quantity', 'price', 'get_total']
    list_filter = ['order__status']
    
    def get_total(self, obj):
        return f"Ksh{obj.get_total()}"
    get_total.short_description = 'Total'

class PaymentAdmin(admin.ModelAdmin):
    list_display = ['id', 'order', 'amount', 'payment_method', 'payment_status', 'payment_date']
    list_filter = ['payment_method', 'payment_date']  # Fixed: use actual field names
    readonly_fields = ['payment_date']
    search_fields = ['order__id', 'transaction_id']
    
    def payment_status(self, obj):
        return obj.status
    payment_status.short_description = 'Status'

# Register your models
admin.site.register(Category, CategoryAdmin)
admin.site.register(MenuItem, MenuItemAdmin)
admin.site.register(Table, TableAdmin)
admin.site.register(Booking, BookingAdmin)
admin.site.register(Order, OrderAdmin)
admin.site.register(OrderItem, OrderItemAdmin)
admin.site.register(Payment, PaymentAdmin)

# Customize admin site header and title
admin.site.site_header = "Restaurant Booking System Administration"
admin.site.site_title = " Admin"
admin.site.index_title = "Welcome to Restaurant Booking System Admin"