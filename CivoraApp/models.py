from django.db import models
from django.contrib.auth.models import User

# Create your models here.

class Complaint(models.Model):
    Category_Choices=[
        ('Road','Road'),
        ('Water','Water'),
        ('Waste','Waste'),
        ('Drainage','Drainage'),
        ('Streetlight','Streetlight'),
        ('Electricity','Electricity'),
        ('Other','Other')
    ]
    Status_Choice=[
        ('Pending','Pending'),
        ('In Progress','In Progress'),
        ('Resolved','Resolved')
    ]
    Priority_Choices = [
    ('Low', 'Low'),
    ('Medium', 'Medium'),
    ('High', 'High')
]

    
    user=models.ForeignKey(User,on_delete=models.CASCADE,null=True)
    title=models.CharField(max_length=200)
    description=models.TextField()
    category=models.CharField(max_length=50,choices=Category_Choices)
    location=models.CharField(max_length=100)
    image=models.ImageField(upload_to='complaints/',blank=True,null=True)
    status=models.CharField(max_length=20,choices=Status_Choice,default='Pending')
    created_at=models.DateTimeField(auto_now_add=True)
    department=models.ForeignKey('Department',on_delete=models.SET_NULL,null=True,blank=True)
    priority = models.CharField(max_length=10,choices=Priority_Choices,default='Medium')
    deadline=models.DateField(null=True,blank=True)
    latitude=models.FloatField(null=True,blank=True)
    longitude=models.FloatField(null=True,blank=True)
    

    def __str__(self):
        return self.title

class Department(models.Model):
    name=models.CharField(max_length=100, unique=True)
    description=models.TextField()

    def __str__(self):
        return self.name


class Location(models.Model):
    name = models.CharField(max_length=100)
    district = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)

    def __str__(self):
        return self.name

class Feedback(models.Model):
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    rating = models.IntegerField()
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.comment

class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.message

class UserProfile(models.Model):

    ROLE_CHOICES = [
        ('Citizen', 'Citizen'),
        ('Department Admin', 'Department Admin'),
        ('Main Admin', 'Main Admin')]
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=30, choices=ROLE_CHOICES, default='Citizen')
    department = models.ForeignKey(Department,on_delete=models.SET_NULL,null=True,blank=True)
    def __str__(self):
        return self.user.username