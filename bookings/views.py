from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Sum, Count
from datetime import datetime, date
import json
from .models import *
from .forms import *

def home(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'bookings/home.html')



def user_login(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'bookings/login.html')

def user_register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Registration successful!')
            return redirect('dashboard')
    else:
        form = UserRegistrationForm()
    return render(request, 'bookings/register.html', {'form': form})

def user_logout(request):
    logout(request)
    return redirect('home')
@login_required
def dashboard(request):
    # Get recent bookings and orders
    recent_bookings = Booking.objects.filter(customer=request.user).order_by('-created_at')[:5]
    recent_orders = Order.objects.filter(customer=request.user).order_by('-order_date')[:5]
    
    # Statistics for the dashboard
    total_bookings = Booking.objects.filter(customer=request.user).count()
    total_orders = Order.objects.filter(customer=request.user).count()
    pending_orders = Order.objects.filter(customer=request.user, status='pending').count()
    
    # Calculate completed orders
    completed_orders = total_orders - pending_orders
    
    # Calculate completion percentage
    completion_percentage = 0
    if total_orders > 0:
        completion_percentage = (completed_orders / total_orders) * 100
    
    context = {
        'recent_bookings': recent_bookings,
        'recent_orders': recent_orders,
        'total_bookings': total_bookings,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'completed_orders': completed_orders,
        'completion_percentage': completion_percentage,
    }
    return render(request, 'bookings/dashboard.html', context)

@login_required
def menu_list(request):
    # Get the category filter from URL parameters
    category_id = request.GET.get('category')
    
    # Get all categories
    categories = Category.objects.all()
    
    # Get menu items with optional category filter
    menu_items = MenuItem.objects.filter(is_available=True)
    
    if category_id:
        menu_items = menu_items.filter(category_id=category_id)
    
    # Prefetch related data efficiently
    menu_items = menu_items.select_related('category')
    
    context = {
        'categories': categories,
        'menu_items': menu_items,
        'selected_category': category_id,
    }
    return render(request, 'bookings/menu_list.html', context)

@login_required
def place_order(request):
    if request.method == 'POST':
        # Get cart data from the form
        cart_data = request.POST.get('cart_items')
        special_instructions = request.POST.get('special_instructions', '')
        
        if cart_data:
            try:
                cart = json.loads(cart_data)
                
                # Check if cart has any items with quantity > 0
                has_items = any(item_data['quantity'] > 0 for item_data in cart.values())
                
                if not has_items:
                    messages.error(request, 'Please add at least one item to your order.')
                    menu_items = MenuItem.objects.filter(is_available=True)
                    return render(request, 'bookings/place_order.html', {'menu_items': menu_items})
                
                # Create new order
                order = Order.objects.create(
                    customer=request.user,
                    special_instructions=special_instructions,
                    total_amount=0  # Will be calculated below
                )
                
                total_amount = 0
                items_created = 0
                
                # Create order items
                for item_id, item_data in cart.items():
                    if item_data['quantity'] > 0:
                        try:
                            menu_item = MenuItem.objects.get(id=item_id, is_available=True)
                            order_item = OrderItem.objects.create(
                                order=order,
                                menu_item=menu_item,
                                quantity=item_data['quantity'],
                                price=menu_item.price
                            )
                            total_amount += order_item.quantity * order_item.price
                            items_created += 1
                        except MenuItem.DoesNotExist:
                            messages.warning(request, f"Menu item with ID {item_id} is no longer available.")
                            continue
                
                if items_created == 0:
                    # No valid items were created, delete the order
                    order.delete()
                    messages.error(request, 'No valid items in your order. Please try again.')
                    menu_items = MenuItem.objects.filter(is_available=True)
                    return render(request, 'bookings/place_order.html', {'menu_items': menu_items})
                
                # Update order total
                order.total_amount = total_amount
                order.save()
                
                # Clear the cart from session if it exists
                if 'cart' in request.session:
                    del request.session['cart']
                
                messages.success(request, f'Order #{order.id} placed successfully! Total: Ksh{total_amount:.2f}')
                return redirect('order_history')
                
            except json.JSONDecodeError:
                messages.error(request, 'Invalid order data. Please try again.')
            except Exception as e:
                messages.error(request, f'Error placing order: {str(e)}')
        else:
            messages.error(request, 'No items selected for order.')
    
    # GET request - show menu items
    menu_items = MenuItem.objects.filter(is_available=True)
    context = {
        'menu_items': menu_items,
    }
    return render(request, 'bookings/place_order.html', context)

@login_required
def my_bookings(request):
    bookings = Booking.objects.filter(customer=request.user).order_by('-created_at')
    
    if request.method == 'POST':
        form = BookingForm(request.POST)
        if form.is_valid():
            booking = form.save(commit=False)
            booking.customer = request.user
            
            # Check if the selected table is available
            selected_table = booking.table
            conflicting_booking = Booking.objects.filter(
                table=selected_table,
                booking_date=booking.booking_date,
                booking_time=booking.booking_time,
                status__in=['pending', 'confirmed']
            ).exists()
            
            if conflicting_booking:
                messages.error(request, 'Sorry, this table is already booked for the selected date and time. Please choose a different table, date, or time.')
            else:
                booking.save()
                messages.success(request, 'Booking created successfully!')
                return redirect('my_bookings')
    else:
        form = BookingForm()
    
    # Set today's date as minimum for date picker
    today = date.today().isoformat()
    
    context = {
        'bookings': bookings,
        'form': form,
        'today': today,
    }
    return render(request, 'bookings/my_bookings.html', context)

@login_required
def booking_details(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, customer=request.user)
    
    # Get associated orders
    associated_orders = Order.objects.filter(booking=booking)
    
    context = {
        'booking': booking,
        'associated_orders': associated_orders,
    }
    return render(request, 'bookings/booking_details.html', context)

@login_required
def cancel_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, customer=request.user)
    if booking.status in ['pending', 'confirmed']:
        booking.status = 'cancelled'
        booking.save()
        messages.success(request, 'Booking cancelled successfully!')
    else:
        messages.error(request, 'Cannot cancel this booking.')
    return redirect('my_bookings')

@login_required
def order_history(request):
    orders = Order.objects.filter(customer=request.user).prefetch_related('items__menu_item').order_by('-order_date')
    
    # Calculate item totals for display
    for order in orders:
        for item in order.items.all():
            item.total_price = item.quantity * item.price
    
    context = {
        'orders': orders,
    }
    return render(request, 'bookings/order_history.html', context)

@login_required
def order_details(request, order_id):
    order = get_object_or_404(Order, id=order_id, customer=request.user)
    
    # Calculate item totals for display
    for item in order.items.all():
        item.total_price = item.quantity * item.price
    
    context = {
        'order': order,
    }
    return render(request, 'bookings/order_details.html', context)

@login_required
def reports(request):
    # Total spent (consider served and ready orders as completed)
    total_spent = Order.objects.filter(
        customer=request.user, 
        status__in=['served', 'ready', 'completed']
    ).aggregate(total=Sum('total_amount'))['total'] or 0
    
    # Favorite categories
    favorite_categories = OrderItem.objects.filter(
        order__customer=request.user
    ).values(
        'menu_item__category__name'
    ).annotate(
        total_ordered=Sum('quantity')
    ).order_by('-total_ordered')[:5]
    
    # Monthly orders for current year - FIXED for SQLite
    current_year = date.today().year
    
    # Method 1: Using Django's database functions (recommended)
    try:
        from django.db.models.functions import ExtractMonth
        monthly_orders = Order.objects.filter(
            customer=request.user,
            order_date__year=current_year
        ).annotate(
            month=ExtractMonth('order_date')
        ).values('month').annotate(
            count=Count('id'),
            total=Sum('total_amount')
        ).order_by('month')
    except:
        # Method 2: Manual calculation if ExtractMonth fails
        monthly_orders = []
        month_names = {
            1: 'January', 2: 'February', 3: 'March', 4: 'April',
            5: 'May', 6: 'June', 7: 'July', 8: 'August',
            9: 'September', 10: 'October', 11: 'November', 12: 'December'
        }
        
        for month in range(1, 13):
            month_orders = Order.objects.filter(
                customer=request.user,
                order_date__year=current_year,
                order_date__month=month
            )
            count = month_orders.count()
            total = month_orders.aggregate(Sum('total_amount'))['total_amount__sum'] or 0
            
            if count > 0:  # Only include months with orders
                monthly_orders.append({
                    'month': month,
                    'month_name': month_names[month],
                    'count': count,
                    'total': total
                })
    
    # Additional statistics
    total_orders_count = Order.objects.filter(customer=request.user).count()
    completed_orders = Order.objects.filter(
        customer=request.user, 
        status__in=['served', 'ready', 'completed']
    ).count()
    
    # Recent orders for activity
    recent_orders = Order.objects.filter(customer=request.user).order_by('-order_date')[:5]
    
    # Average order value
    avg_order_value = total_spent / completed_orders if completed_orders > 0 else 0
    
    # Success rate
    success_rate = (completed_orders / total_orders_count * 100) if total_orders_count > 0 else 0
    
    context = {
        'total_spent': total_spent,
        'favorite_categories': favorite_categories,
        'monthly_orders': monthly_orders,
        'total_orders_count': total_orders_count,
        'completed_orders': completed_orders,
        'recent_orders': recent_orders,
        'avg_order_value': avg_order_value,
        'success_rate': success_rate,
        'current_year': current_year,
    }
    return render(request, 'bookings/reports.html', context)

# API views for AJAX requests
@login_required
def get_available_tables(request):
    booking_date = request.GET.get('date')
    booking_time = request.GET.get('time')
    people = request.GET.get('people', 1)
    
    if booking_date and booking_time:
        try:
            # Convert people to integer
            people = int(people)
            if people < 1:
                return JsonResponse({'tables': [], 'error': 'Number of people must be at least 1'})
            
            # Logic to find available tables
            booked_tables = Booking.objects.filter(
                booking_date=booking_date,
                booking_time=booking_time,
                status__in=['pending', 'confirmed']
            ).values_list('table_id', flat=True)
            
            available_tables = Table.objects.filter(
                capacity__gte=people,
                is_available=True
            ).exclude(id__in=booked_tables)
            
            tables_data = [
                {
                    'id': table.id, 
                    'number': table.number, 
                    'capacity': table.capacity,
                    'type': table.get_table_type_display()
                }
                for table in available_tables
            ]
            
            return JsonResponse({'tables': tables_data})
            
        except ValueError:
            return JsonResponse({'tables': [], 'error': 'Invalid number of people'})
        except Exception as e:
            return JsonResponse({'tables': [], 'error': str(e)})
    
    return JsonResponse({'tables': [], 'error': 'Missing date or time'})

@login_required
def add_to_cart(request):
    if request.method == 'POST':
        try:
            item_id = request.POST.get('item_id')
            quantity = int(request.POST.get('quantity', 1))
            
            # Validate menu item exists and is available
            menu_item = MenuItem.objects.get(id=item_id, is_available=True)
            
            # Implement cart functionality using session
            cart = request.session.get('cart', {})
            
            if quantity > 0:
                cart[item_id] = quantity
            else:
                # Remove item if quantity is 0
                cart.pop(item_id, None)
            
            request.session['cart'] = cart
            request.session.modified = True
            
            cart_count = sum(cart.values())
            
            return JsonResponse({
                'success': True, 
                'cart_count': cart_count,
                'message': f'{menu_item.name} added to cart' if quantity > 0 else f'{menu_item.name} removed from cart'
            })
            
        except MenuItem.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Menu item not available'})
        except ValueError:
            return JsonResponse({'success': False, 'error': 'Invalid quantity'})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

@login_required
def get_cart_count(request):
    """API endpoint to get current cart count"""
    cart = request.session.get('cart', {})
    cart_count = sum(cart.values())
    return JsonResponse({'cart_count': cart_count})

@login_required
def clear_cart(request):
    """Clear the cart"""
    if 'cart' in request.session:
        del request.session['cart']
        request.session.modified = True
    return JsonResponse({'success': True, 'message': 'Cart cleared'})