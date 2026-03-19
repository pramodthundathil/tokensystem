from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from drf_spectacular.utils import extend_schema
from users.models import CustomUser
from .models import SystemConfig, Token, QueueHistory
from .serializers import SystemConfigSerializer, TokenSerializer
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from django.utils import timezone

def is_admin(user):
    return user.is_authenticated and user.role == CustomUser.RoleChoices.ADMIN

@login_required
@user_passes_test(is_admin, login_url='/signin/')
def admin_dashboard(request):
    """
    Renders the custom HTML dashboard Overview for Admin users.
    Contains high-level stats and quick links.
    """
    today = timezone.localtime().date()
    tokens_today = Token.objects.filter(created_at__date=today)
    
    total_issued = tokens_today.count()
    served = tokens_today.filter(status__in=[Token.StatusChoices.CALLED, Token.StatusChoices.SERVED]).count()
    waiting = tokens_today.filter(status=Token.StatusChoices.WAITING).count()
    
    served_percentage = round((served / total_issued) * 100) if total_issued > 0 else 0
    
    called_tokens = tokens_today.exclude(called_at__isnull=True)
    avg_wait = 0
    if called_tokens.exists():
        wait_times = [(t.called_at - t.created_at).total_seconds() / 60.0 for t in called_tokens]
        avg_wait = round(sum(wait_times) / len(wait_times))
        
    active_counters = called_tokens.values('counter').distinct().count()
    
    # Fetch recent history
    recent_history = QueueHistory.objects.all().order_by('-reset_at')[:5]

    context = {
        'total_issued': total_issued,
        'served': served,
        'served_percentage': served_percentage,
        'waiting': waiting,
        'avg_wait': avg_wait,
        'active_counters': active_counters,
        'recent_history': recent_history,
        'current_tab': 'overview'
    }
    
    return render(request, 'home/admin_dashboard.html', context)


@login_required
@user_passes_test(is_admin, login_url='/signin/')
def admin_config(request):
    """
    Renders the visual editor page for Theme and System configuration.
    Handles updating the SystemConfig when the form is submitted.
    """
    config = SystemConfig.objects.first()
    if not config:
        config = SystemConfig.objects.create()

    if request.method == 'POST':
        # TV display config
        config.tv_background_type = request.POST.get('tv_background_type', config.tv_background_type)
        config.tv_prebuilt_theme = request.POST.get('tv_prebuilt_theme', config.tv_prebuilt_theme)
        config.tv_primary_color = request.POST.get('tv_primary_color', config.tv_primary_color)
        config.tv_secondary_color = request.POST.get('tv_secondary_color', config.tv_secondary_color)
        config.tv_gradient_direction = request.POST.get('tv_gradient_direction', config.tv_gradient_direction)
        config.tv_form_color = request.POST.get('tv_form_color', config.tv_form_color)
        config.tv_text_color = request.POST.get('tv_text_color', config.tv_text_color)
        
        # Dispenser config
        config.dispenser_background_type = request.POST.get('dispenser_background_type', config.dispenser_background_type)
        config.dispenser_prebuilt_theme = request.POST.get('dispenser_prebuilt_theme', config.dispenser_prebuilt_theme)
        config.dispenser_primary_color = request.POST.get('dispenser_primary_color', config.dispenser_primary_color)
        config.dispenser_secondary_color = request.POST.get('dispenser_secondary_color', config.dispenser_secondary_color)
        config.dispenser_gradient_direction = request.POST.get('dispenser_gradient_direction', config.dispenser_gradient_direction)
        config.dispenser_form_color = request.POST.get('dispenser_form_color', config.dispenser_form_color)
        config.dispenser_text_color = request.POST.get('dispenser_text_color', config.dispenser_text_color)
        
        config.queue_mode = request.POST.get('queue_mode', config.queue_mode)
        config.save()
        messages.success(request, 'System configuration updated successfully.')
        return redirect('admin_config')

    context = {
        'config': config,
        'current_tab': 'config'
    }
    
    return render(request, 'home/admin_config.html', context)

@login_required
@user_passes_test(is_admin, login_url='/signin/')
def admin_reset_queue(request):
    """
    Saves the tokens' summary into QueueHistory, resets the tokens for the current day,
    and broadcasts the event via WebSockets.
    """
    today = timezone.localtime().date()
    tokens_today = Token.objects.filter(created_at__date=today)
    
    # Calculate stats for history
    total_issued = tokens_today.count()
    if total_issued > 0:
        served = tokens_today.filter(status__in=[Token.StatusChoices.CALLED, Token.StatusChoices.SERVED]).count()
        pending = tokens_today.filter(status=Token.StatusChoices.WAITING).count()
        
        called_tokens = tokens_today.exclude(called_at__isnull=True)
        avg_wait = 0
        if called_tokens.exists():
            wait_times = [(t.called_at - t.created_at).total_seconds() / 60.0 for t in called_tokens]
            avg_wait = round(sum(wait_times) / len(wait_times))
            
        # Save History
        QueueHistory.objects.create(
            total_issued=total_issued,
            served=served,
            pending=pending,
            avg_wait_minutes=avg_wait
        )
        
    # Delete all tokens created today
    tokens_today.delete()
    
    # Broadcast reset to Counter/TV monitors
    broadcast_tokens_update(action='reset', message="Today's queue has been reset by Admin.")
    
    messages.success(request, "Today's queue has been completely reset.")
    return redirect('admin_dashboard')

@login_required
@user_passes_test(is_admin, login_url='/signin/')
def admin_history(request):
    """
    Renders a custom UI for viewing the queue history list,
    with interactive date filtering.
    """
    start_date_str = request.GET.get('start_date')
    end_date_str = request.GET.get('end_date')
    
    thirty_days_ago = timezone.now() - timezone.timedelta(days=30)
    history_logs = QueueHistory.objects.all()

    if start_date_str:
        history_logs = history_logs.filter(reset_at__date__gte=start_date_str)
    else:
        # Default to 30 days only if no custom filter is applied
        if not end_date_str:
            history_logs = history_logs.filter(reset_at__gte=thirty_days_ago)
            
    if end_date_str:
        history_logs = history_logs.filter(reset_at__date__lte=end_date_str)

    history_logs = history_logs.order_by('-reset_at')
    
    context = {
        'history_logs': history_logs,
        'current_tab': 'history',
        'start_date': start_date_str,
        'end_date': end_date_str
    }
    return render(request, 'home/admin_history.html', context)

@login_required
@user_passes_test(is_admin, login_url='/signin/')
def admin_users(request):
    """
    Renders a custom Tailwind table managing all staff and users.
    """
    users = CustomUser.objects.all().order_by('-date_joined')
    
    context = {
        'users': users,
        'current_tab': 'users'
    }
    return render(request, 'home/admin_users.html', context)

@login_required
@user_passes_test(is_admin, login_url='/signin/')
def admin_user_create(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email', '')
        password = request.POST.get('password')
        role = request.POST.get('role', 'STAFF')
        
        if CustomUser.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return redirect('admin_user_create')
            
        user = CustomUser.objects.create_user(username=username, email=email, password=password, role=role)
        messages.success(request, f'User {username} created successfully.')
        return redirect('admin_users')
        
    return render(request, 'home/admin_user_form.html', {'action': 'Create', 'current_tab': 'users'})

@login_required
@user_passes_test(is_admin, login_url='/signin/')
def admin_user_edit(request, user_id):
    from django.shortcuts import get_object_or_404
    user_obj = get_object_or_404(CustomUser, id=user_id)
    
    if request.method == 'POST':
        user_obj.username = request.POST.get('username')
        user_obj.email = request.POST.get('email', '')
        user_obj.role = request.POST.get('role', user_obj.role)
        
        # update password if provided
        new_password = request.POST.get('password')
        if new_password:
            user_obj.set_password(new_password)
            
        is_active = request.POST.get('is_active')
        user_obj.is_active = True if is_active == 'on' else False
        
        user_obj.save()
        messages.success(request, f'User {user_obj.username} updated successfully.')
        return redirect('admin_users')
        
    return render(request, 'home/admin_user_form.html', {'action': 'Edit', 'user_obj': user_obj, 'current_tab': 'users'})

@login_required
@user_passes_test(is_admin, login_url='/signin/')
def admin_user_delete(request, user_id):
    from django.shortcuts import get_object_or_404
    user_obj = get_object_or_404(CustomUser, id=user_id)
    # prevent deleting self
    if user_obj == request.user:
        messages.error(request, 'You cannot delete yourself.')
    else:
        user_obj.delete()
        messages.success(request, 'User deleted successfully.')
    return redirect('admin_users')

def signin(request):
    if request.user.is_authenticated and request.user.role == CustomUser.RoleChoices.ADMIN:
        return redirect('admin_dashboard')

    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')
        user = authenticate(request, username=u, password=p)
        
        if user is not None:
            if user.role == CustomUser.RoleChoices.ADMIN:
                login(request, user)
                return redirect('admin_dashboard')
            elif user.role == CustomUser.RoleChoices.COUNTER:
                login(request, user)
                return redirect('counter_screen')
            else:
                messages.error(request, 'Access Denied: Only Administrators can access this dashboard.')
        else:
            messages.error(request, 'Invalid username or password.')
            
    return render(request, 'home/signin.html')

def custom_logout(request):
    logout(request)
    return redirect('signin')

@login_required(login_url='/signin/')
def counter_screen(request):
    """
    Renders the Counter Logic Screen, passing waiting list and call history
    directly as template context (no frontend API calls required).
    """
    waiting_tokens = Token.objects.filter(status=Token.StatusChoices.WAITING).order_by('created_at')
    called_tokens = Token.objects.filter(status=Token.StatusChoices.CALLED).order_by('-called_at')[:10]

    # The token this counter is currently serving
    my_token = Token.objects.filter(
        status=Token.StatusChoices.CALLED,
        counter=request.user
    ).order_by('-called_at').first()

    context = {
        'waiting_tokens': waiting_tokens,
        'called_tokens': called_tokens,
        'my_token': my_token,
        'waiting_count': waiting_tokens.count(),
    }
    return render(request, 'home/counter_screen.html', context)


@login_required(login_url='/signin/')
def counter_call_next(request):
    """
    Called via POST form. Calls the next waiting token and assigns it
    to the current counter user, then redirects back to counter screen.
    """
    if request.method == 'POST':
        oldest_waiting = Token.objects.filter(
            status=Token.StatusChoices.WAITING
        ).order_by('created_at').first()

        if oldest_waiting:
            oldest_waiting.status = Token.StatusChoices.CALLED
            oldest_waiting.counter = request.user
            oldest_waiting.called_at = timezone.now()
            oldest_waiting.save()
            broadcast_tokens_update(
                action='call',
                message=f'Token {oldest_waiting.token_number} called by {request.user.username}'
            )
        else:
            messages.warning(request, 'No tokens waiting in the queue.')
    return redirect('counter_screen')


@login_required(login_url='/signin/')
def counter_recall(request, token_id):
    """
    Re-announces a previously called token (updates called_at).
    """
    if request.method == 'POST':
        from django.shortcuts import get_object_or_404
        token = get_object_or_404(Token, id=token_id, status=Token.StatusChoices.CALLED)
        token.called_at = timezone.now()
        token.counter = request.user
        token.save()
        broadcast_tokens_update(
            action='recall',
            message=f'Token {token.token_number} recalled by {request.user.username}'
        )
    return redirect('counter_screen')


@login_required(login_url='/signin/')
def counter_serve_done(request, token_id):
    """
    Marks a called token as SERVED (done).
    """
    if request.method == 'POST':
        from django.shortcuts import get_object_or_404
        token = get_object_or_404(Token, id=token_id)
        token.status = Token.StatusChoices.SERVED
        token.save()
        broadcast_tokens_update(
            action='served',
            message=f'Token {token.token_number} marked served'
        )
    return redirect('counter_screen')

@extend_schema(
    summary="Get System Configuration",
    description="Returns the global queue configuration and color themes for external devices (TV displays and Dispensers) to poll on startup.",
    responses={200: SystemConfigSerializer},
    tags=["Configuration"],
)
class SystemConfigAPIView(APIView):
    # Depending on requirements, we can leave this open or require IsAuthenticated
    # Allowing open access for kiosks simplifies networking, so we'll omit permission_classes for now.
    
    def get(self, request, *args, **kwargs):
        config, created = SystemConfig.objects.get_or_create()
        
        # Determine the user role, defaulting to None if unauthenticated
        role = getattr(request.user, 'role', None)

        if role == 'DISPLAY':
            return Response({
                'queue_mode': config.queue_mode,
                'background_type': config.tv_background_type,
                'prebuilt_theme': config.tv_prebuilt_theme,
                'primary_color': config.tv_primary_color,
                'secondary_color': config.tv_secondary_color,
                'gradient_direction': config.tv_gradient_direction,
                'form_color': config.tv_form_color,
                'text_color': config.tv_text_color,
            })
        elif role == 'DISPENSER':
            return Response({
                'queue_mode': config.queue_mode,
                'background_type': config.dispenser_background_type,
                'prebuilt_theme': config.dispenser_prebuilt_theme,
                'primary_color': config.dispenser_primary_color,
                'secondary_color': config.dispenser_secondary_color,
                'gradient_direction': config.dispenser_gradient_direction,
                'form_color': config.dispenser_form_color,
                'text_color': config.dispenser_text_color,
            })

        # Return full payload for all other user roles (ADMIN, STAFF, COUNTER) or anonymous
        serializer = SystemConfigSerializer(config)
        return Response(serializer.data)

def broadcast_tokens_update(action='update', message=''):
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        'tokens_group',
        {
            'type': 'token_update',
            'action': action,
            'message': message
        }
    )

class TokenGenerateAPIView(APIView):
    permission_classes = []
    
    def post(self, request, *args, **kwargs):
        # Only look at today's tokens so numbering restarts from 1 after a daily reset
        today = timezone.localtime().date()
        last_token = Token.objects.filter(created_at__date=today).order_by('-token_number').first()
        new_number = 1 if not last_token else last_token.token_number + 1
        
        token = Token.objects.create(token_number=new_number)
        
        # Broadcast the new token
        broadcast_tokens_update(action='generate', message=f'Token {new_number} generated')
        
        return Response(TokenSerializer(token).data, status=status.HTTP_201_CREATED)

class TokenCallAPIView(APIView):
    def post(self, request, *args, **kwargs):
        # Must be authenticated to call a token (Counter/Staff/Admin)
        if not request.user.is_authenticated:
            return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)
            
        oldest_waiting = Token.objects.filter(status=Token.StatusChoices.WAITING).order_by('created_at').first()
        if not oldest_waiting:
            return Response({'message': 'No tokens waiting'}, status=status.HTTP_404_NOT_FOUND)
            
        oldest_waiting.status = Token.StatusChoices.CALLED
        oldest_waiting.counter = request.user
        oldest_waiting.called_at = timezone.now()
        oldest_waiting.save()
        
        broadcast_tokens_update(action='call', message=f'Token {oldest_waiting.token_number} called by {request.user.username}')
        
        return Response(TokenSerializer(oldest_waiting).data)

class TokenDisplayAPIView(APIView):
    permission_classes = []

    def get(self, request, *args, **kwargs):
        waiting_tokens = Token.objects.filter(status=Token.StatusChoices.WAITING).order_by('created_at')
        called_tokens = Token.objects.filter(status=Token.StatusChoices.CALLED).order_by('-called_at')[:10]  # Last 10 called
        
        data = {
            'waiting_count': waiting_tokens.count(),
            'waiting_tokens': TokenSerializer(waiting_tokens, many=True).data,
            'called_tokens': TokenSerializer(called_tokens, many=True).data,
            'next_waiting': TokenSerializer(waiting_tokens.first()).data if waiting_tokens.exists() else None
        }
        return Response(data)


class TokenRecallAPIView(APIView):
    def post(self, request, token_id, *args, **kwargs):
        """Re-announces a previously called token (updates called_at timestamp)."""
        if not request.user.is_authenticated:
            return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)
        
        from django.shortcuts import get_object_or_404
        token = get_object_or_404(Token, id=token_id, status=Token.StatusChoices.CALLED)
        
        token.called_at = timezone.now()
        token.counter = request.user
        token.save()
        
        broadcast_tokens_update(action='recall', message=f'Token {token.token_number} recalled by {request.user.username}')
        
        return Response(TokenSerializer(token).data)

class TokenResetAPIView(APIView):
    def post(self, request, *args, **kwargs):
        if not request.user.is_authenticated or request.user.role != CustomUser.RoleChoices.ADMIN:
            return Response({'error': 'Admin permissions required'}, status=status.HTTP_403_FORBIDDEN)
            
        today = timezone.localtime().date()
        tokens_today = Token.objects.filter(created_at__date=today)
        
        # Calculate stats for history
        total_issued = tokens_today.count()
        if total_issued > 0:
            served = tokens_today.filter(status__in=[Token.StatusChoices.CALLED, Token.StatusChoices.SERVED]).count()
            pending = tokens_today.filter(status=Token.StatusChoices.WAITING).count()
            
            called_tokens = tokens_today.exclude(called_at__isnull=True)
            avg_wait = 0
            if called_tokens.exists():
                wait_times = [(t.called_at - t.created_at).total_seconds() / 60.0 for t in called_tokens]
                avg_wait = round(sum(wait_times) / len(wait_times))
                
            # Save History
            QueueHistory.objects.create(
                total_issued=total_issued,
                served=served,
                pending=pending,
                avg_wait_minutes=avg_wait
            )
            
        tokens_today.delete()
        broadcast_tokens_update(action='reset', message='All tokens have been reset')
        return Response({'message': 'Tokens reset successfully and history saved'})