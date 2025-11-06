from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import render, redirect
from django.core.mail import send_mail
from django.conf import settings
from django.db import transaction
from django.db.models import Sum, Q
from django.utils import timezone
from django.http import JsonResponse
import uuid
from decimal import Decimal
from .models import Service, EscrowAccount, Transaction, Payment, Dispute

def signup_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        email = request.POST['gmail']
        password = request.POST['password']
        continuepas = request.POST['continue']
        if User.objects.filter(username=username).exists():
            messages.error(request, 'This Username Already Used')
            return redirect('/signup/')

        if User.objects.filter(email=email).exists():
            messages.error(request, 'This Email Already Used')
            return redirect('/signup/')
       
        user = User.objects.create_user(username=username, email=email, password=password)
        user.save()
        messages.success(request, 'The Account Created Successfully ')
        return redirect('/login/')

    return render(request, 'signup.html')

def login_view(request):
    if request.method == 'POST':
        username = request.POST['email']
        password = request.POST['password']

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            messages.success(request, 'Login successful')
            return redirect('/home/')  # أو روح للصفحة الرئيسية
            
        else:
            messages.error(request, 'The Username or Password is incorrect.')
            return redirect('/login/')

    return render(request, 'login.html')


class CustomLoginView(LoginView):
    template_name = 'index.html'

    def get_success_url(self):
        dev_username = getattr(settings, 'DEV_USERNAME', None)
        if self.request.user.is_authenticated and dev_username:
            if self.request.user.username == dev_username:
                return '/dev/'

        return super().get_success_url()


@login_required
def dev_view(request):
    return render(request, 'dev.html')

def forgot_password(request):
    if request.method == "POST":
        email = request.POST.get("email")
        
        # هنا ممكن تعمل check لو الإيميل موجود في الـ DB
        reset_token = str(uuid.uuid4())  # رابط إعادة تعيين عشوائي
        
        reset_link = f"http://yourdomain.com/reset/confirm/{reset_token}/"
        
        # إرسال الإيميل
        send_mail(
            subject="Reset Your Password",
            message=f"Click the link to reset your password: {reset_link}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )
        
        return render(request, "forgot_password_done.html")
    
    return render(request, "forgot_password.html")

@login_required
def home_view(request):
    """الصفحة الرئيسية بعد تسجيل الدخول"""
    return render(request, 'home.html')

# ========== ESCROW SYSTEM VIEWS ==========

@login_required
def escrow_dashboard(request):
    """لوحة تحكم نظام Escrow"""
    try:
        escrow_account = EscrowAccount.objects.get(user=request.user)
    except EscrowAccount.DoesNotExist:
        escrow_account = EscrowAccount.objects.create(user=request.user)
    
    # المعاملات كبائع
    seller_transactions = Transaction.objects.filter(seller=request.user).order_by('-created_at')[:10]
    
    # المعاملات كمشتري
    buyer_transactions = Transaction.objects.filter(buyer=request.user).order_by('-created_at')[:10]
    
    # إحصائيات
    total_earned = Transaction.objects.filter(seller=request.user, status='completed').aggregate(
        total=Sum('amount'))['total'] or 0
    total_spent = Transaction.objects.filter(buyer=request.user, status='completed').aggregate(
        total=Sum('amount'))['total'] or 0
    
    context = {
        'escrow_account': escrow_account,
        'seller_transactions': seller_transactions,
        'buyer_transactions': buyer_transactions,
        'total_earned': total_earned,
        'total_spent': total_spent,
    }
    return render(request, 'escrow/dashboard.html', context)

@login_required
def create_transaction(request):
    """إنشاء معاملة جديدة"""
    if request.method == 'POST':
        seller_username = request.POST.get('seller_username')
        amount = request.POST.get('amount')
        description = request.POST.get('description')
        service_id = request.POST.get('service_id')
        delivery_deadline = request.POST.get('delivery_deadline')
        buyer_notes = request.POST.get('buyer_notes', '')
        
        try:
            seller = User.objects.get(username=seller_username)
            amount = Decimal(amount)
            
            if amount <= 0:
                messages.error(request, 'المبلغ يجب أن يكون أكبر من صفر')
                return redirect('create_transaction')
            
            # التحقق من وجود حساب Escrow للمشتري
            buyer_account, created = EscrowAccount.objects.get_or_create(user=request.user)
            
            if buyer_account.balance < amount:
                messages.error(request, 'رصيدك غير كافي لإتمام هذه المعاملة')
                return redirect('create_transaction')
            
            # إنشاء المعاملة
            transaction_obj = Transaction.objects.create(
                buyer=request.user,
                seller=seller,
                amount=amount,
                description=description,
                service_id=service_id if service_id else None,
                delivery_deadline=delivery_deadline if delivery_deadline else None,
                buyer_notes=buyer_notes,
                status='pending'
            )
            # إرسال بريد للمطور للمراجعة
            try:
                dev_email = getattr(settings, 'DEV_EMAIL', None)
                if dev_email:
                    approve_url = request.build_absolute_uri(f"/escrow/dev/approve/{transaction_obj.transaction_id}/")
                    reject_url = request.build_absolute_uri(f"/escrow/dev/reject/{transaction_obj.transaction_id}/")
                    send_mail(
                        subject=f"Dev Review: Transaction {transaction_obj.transaction_id}",
                        message=(
                            f"New transaction needs review\n"
                            f"Buyer: {request.user.username}\n"
                            f"Seller: {seller.username}\n"
                            f"Amount: {amount}\n\n"
                            f"Approve: {approve_url}\nReject: {reject_url}"
                        ),
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[dev_email],
                        fail_silently=True,
                    )
            except Exception:
                pass
            
            # إنشاء الدفع
            Payment.objects.create(
                transaction=transaction_obj,
                amount=amount,
                status='pending'
            )
            
            messages.success(request, f'تم إنشاء المعاملة بنجاح. رقم المعاملة: {transaction_obj.transaction_id}')
            return redirect('transaction_detail', transaction_id=transaction_obj.transaction_id)
            
        except User.DoesNotExist:
            messages.error(request, 'المستخدم المحدد غير موجود')
        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')
    
    services = Service.objects.all()
    return render(request, 'escrow/create_transaction.html', {'services': services})

@login_required
def transaction_detail(request, transaction_id):
    """تفاصيل المعاملة"""
    transaction_obj = get_object_or_404(Transaction, transaction_id=transaction_id)
    
    # التحقق من أن المستخدم له علاقة بالمعاملة
    if transaction_obj.buyer != request.user and transaction_obj.seller != request.user:
        messages.error(request, 'ليس لديك صلاحية لعرض هذه المعاملة')
        return redirect('escrow_dashboard')
    
    context = {
        'transaction': transaction_obj,
        'is_buyer': transaction_obj.buyer == request.user,
        'is_seller': transaction_obj.seller == request.user,
    }
    return render(request, 'escrow/transaction_detail.html', context)

@login_required
def confirm_transaction(request, transaction_id):
    """تأكيد المعاملة من البائع"""
    transaction_obj = get_object_or_404(Transaction, transaction_id=transaction_id)
    
    if transaction_obj.seller != request.user:
        messages.error(request, 'ليس لديك صلاحية لتأكيد هذه المعاملة')
        return redirect('escrow_dashboard')
    
    if transaction_obj.status != 'pending':
        messages.error(request, 'لا يمكن تأكيد هذه المعاملة')
        return redirect('transaction_detail', transaction_id=transaction_id)
    
    try:
        with transaction.atomic():
            # تأكيد المعاملة
            transaction_obj.status = 'confirmed'
            transaction_obj.save()
            
            # خصم المبلغ من حساب المشتري
            buyer_account = EscrowAccount.objects.get(user=transaction_obj.buyer)
            buyer_account.balance -= transaction_obj.amount
            buyer_account.save()
            
            # تحديث حالة الدفع
            payment = transaction_obj.payment
            payment.status = 'completed'
            payment.completed_at = timezone.now()
            payment.save()
            
            messages.success(request, 'تم تأكيد المعاملة بنجاح')
            
    except Exception as e:
        messages.error(request, f'حدث خطأ: {str(e)}')
    
    return redirect('transaction_detail', transaction_id=transaction_id)

@login_required
def complete_transaction(request, transaction_id):
    """إكمال المعاملة من المشتري"""
    transaction_obj = get_object_or_404(Transaction, transaction_id=transaction_id)
    
    if transaction_obj.buyer != request.user:
        messages.error(request, 'ليس لديك صلاحية لإكمال هذه المعاملة')
        return redirect('escrow_dashboard')
    
    if transaction_obj.status != 'confirmed':
        messages.error(request, 'لا يمكن إكمال هذه المعاملة')
        return redirect('transaction_detail', transaction_id=transaction_id)
    
    try:
        with transaction.atomic():
            # إكمال المعاملة
            transaction_obj.status = 'completed'
            transaction_obj.completed_at = timezone.now()
            transaction_obj.save()
            
            # إضافة المبلغ لحساب البائع
            seller_account, created = EscrowAccount.objects.get_or_create(user=transaction_obj.seller)
            seller_account.balance += transaction_obj.amount
            seller_account.save()
            
            messages.success(request, 'تم إكمال المعاملة بنجاح')
            
    except Exception as e:
        messages.error(request, f'حدث خطأ: {str(e)}')
    
    return redirect('transaction_detail', transaction_id=transaction_id)

@login_required
def cancel_transaction(request, transaction_id):
    """إلغاء المعاملة"""
    transaction_obj = get_object_or_404(Transaction, transaction_id=transaction_id)
    
    if transaction_obj.buyer != request.user and transaction_obj.seller != request.user:
        messages.error(request, 'ليس لديك صلاحية لإلغاء هذه المعاملة')
        return redirect('escrow_dashboard')
    
    if transaction_obj.status not in ['pending', 'confirmed']:
        messages.error(request, 'لا يمكن إلغاء هذه المعاملة')
        return redirect('transaction_detail', transaction_id=transaction_id)
    
    try:
        with transaction.atomic():
            # إلغاء المعاملة
            transaction_obj.status = 'cancelled'
            transaction_obj.save()
            
            # إرجاع المبلغ للمشتري إذا كان قد تم خصمه
            if transaction_obj.payment.status == 'completed':
                buyer_account = EscrowAccount.objects.get(user=transaction_obj.buyer)
                buyer_account.balance += transaction_obj.amount
                buyer_account.save()
                
                # تحديث حالة الدفع
                payment = transaction_obj.payment
                payment.status = 'refunded'
                payment.save()
            
            messages.success(request, 'تم إلغاء المعاملة بنجاح')
            
    except Exception as e:
        messages.error(request, f'حدث خطأ: {str(e)}')
    
    return redirect('transaction_detail', transaction_id=transaction_id)

@login_required
def create_dispute(request, transaction_id):
    """إنشاء نزاع"""
    transaction_obj = get_object_or_404(Transaction, transaction_id=transaction_id)
    
    if transaction_obj.buyer != request.user and transaction_obj.seller != request.user:
        messages.error(request, 'ليس لديك صلاحية لإنشاء نزاع لهذه المعاملة')
        return redirect('escrow_dashboard')
    
    if request.method == 'POST':
        reason = request.POST.get('reason')
        
        if not reason:
            messages.error(request, 'يجب كتابة سبب النزاع')
            return redirect('create_dispute', transaction_id=transaction_id)
        
        # إنشاء النزاع
        dispute = Dispute.objects.create(
            transaction=transaction_obj,
            created_by=request.user,
            reason=reason
        )
        
        # تحديث حالة المعاملة
        transaction_obj.status = 'disputed'
        transaction_obj.save()
        
        messages.success(request, 'تم إنشاء النزاع بنجاح')
        return redirect('transaction_detail', transaction_id=transaction_id)
    
    return render(request, 'escrow/create_dispute.html', {'transaction': transaction_obj})


@login_required
def dev_approve_transaction(request, transaction_id):
    if request.user.username != getattr(settings, 'DEV_USERNAME', ''):
        messages.error(request, 'غير مصرح')
        return redirect('escrow_dashboard')
    transaction_obj = get_object_or_404(Transaction, transaction_id=transaction_id)
    transaction_obj.dev_review_status = 'approved'
    transaction_obj.dev_reviewed_at = timezone.now()
    transaction_obj.save()
    messages.success(request, f'تمت الموافقة على المعاملة {transaction_id}')
    return redirect('transaction_detail', transaction_id=transaction_id)


@login_required
def dev_reject_transaction(request, transaction_id):
    if request.user.username != getattr(settings, 'DEV_USERNAME', ''):
        messages.error(request, 'غير مصرح')
        return redirect('escrow_dashboard')
    transaction_obj = get_object_or_404(Transaction, transaction_id=transaction_id)
    transaction_obj.dev_review_status = 'rejected'
    transaction_obj.dev_reviewed_at = timezone.now()
    transaction_obj.save()
    messages.success(request, f'تم رفض المعاملة {transaction_id}')
    return redirect('transaction_detail', transaction_id=transaction_id)

@login_required
def add_funds(request):
    """إضافة أموال للحساب"""
    try:
        escrow_account = EscrowAccount.objects.get(user=request.user)
    except EscrowAccount.DoesNotExist:
        escrow_account = EscrowAccount.objects.create(user=request.user)
    
    if request.method == 'POST':
        amount = request.POST.get('amount')
        
        try:
            amount = Decimal(amount)
            if amount <= 0:
                messages.error(request, 'المبلغ يجب أن يكون أكبر من صفر')
                return redirect('add_funds')
            
            # إضافة المبلغ للحساب
            escrow_account.balance += amount
            escrow_account.save()
            
            messages.success(request, f'تم إضافة ${amount} لحسابك بنجاح')
            return redirect('escrow_dashboard')
            
        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')
    
    context = {'escrow_account': escrow_account}
    return render(request, 'escrow/add_funds.html', context)

@login_required
def transaction_list(request):
    """قائمة المعاملات"""
    transactions = Transaction.objects.filter(
        Q(buyer=request.user) | Q(seller=request.user)
    ).order_by('-created_at')
    
    return render(request, 'escrow/transaction_list.html', {'transactions': transactions})