from django.db import models
from django.contrib.auth.models import User
import random
import uuid

def generate_service_code():
    return int(''.join([str(random.randint(1, 9)) for _ in range(6)]))

def generate_transaction_id():
    return str(uuid.uuid4())[:8].upper()

class Service(models.Model):
    name = models.CharField(max_length=255)
    code = models.IntegerField(default=generate_service_code)

class EscrowAccount(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username} - ${self.balance}"

class Transaction(models.Model):
    STATUS_CHOICES = [
        ('pending', 'معلق'),
        ('confirmed', 'مؤكد'),
        ('in_progress', 'قيد التنفيذ'),
        ('completed', 'مكتمل'),
        ('cancelled', 'ملغي'),
        ('disputed', 'متنازع عليه'),
    ]
    DEV_REVIEW_CHOICES = [
        ('pending', 'بانتظار موافقة المطور'),
        ('approved', 'تمت الموافقة من المطور'),
        ('rejected', 'تم الرفض من المطور'),
    ]
    
    transaction_id = models.CharField(max_length=8, default=generate_transaction_id, unique=True)
    buyer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='buyer_transactions')
    seller = models.ForeignKey(User, on_delete=models.CASCADE, related_name='seller_transactions')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # مراجعة المطور
    dev_review_status = models.CharField(max_length=20, choices=DEV_REVIEW_CHOICES, default='pending')
    dev_reviewed_at = models.DateTimeField(null=True, blank=True)
    
    # تفاصيل إضافية
    service = models.ForeignKey(Service, on_delete=models.SET_NULL, null=True, blank=True)
    delivery_deadline = models.DateTimeField(null=True, blank=True)
    buyer_notes = models.TextField(blank=True)
    seller_notes = models.TextField(blank=True)
    
    def __str__(self):
        return f"Transaction {self.transaction_id} - {self.buyer.username} to {self.seller.username} - ${self.amount}"

class Payment(models.Model):
    PAYMENT_STATUS_CHOICES = [
        ('pending', 'معلق'),
        ('completed', 'مكتمل'),
        ('failed', 'فشل'),
        ('refunded', 'مسترد'),
    ]
    
    transaction = models.OneToOneField(Transaction, on_delete=models.CASCADE, related_name='payment')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='pending')
    payment_method = models.CharField(max_length=50, default='escrow_balance')
    payment_reference = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"Payment for {self.transaction.transaction_id} - ${self.amount}"

class Dispute(models.Model):
    DISPUTE_STATUS_CHOICES = [
        ('open', 'مفتوح'),
        ('resolved', 'محلول'),
        ('closed', 'مغلق'),
    ]
    
    transaction = models.OneToOneField(Transaction, on_delete=models.CASCADE, related_name='dispute')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=DISPUTE_STATUS_CHOICES, default='open')
    resolution = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"Dispute for {self.transaction.transaction_id} by {self.created_by.username}"
