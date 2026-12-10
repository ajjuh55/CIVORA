from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from rest_framework.authtoken.models import Token
from rest_framework.response import Response
from rest_framework.views import APIView, status
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from django.db.models import Count
from CivoraApp.models import *
from CivoraApp.serializers import *


# USER ROLE FUNCTION
def get_user_role(user):
    profile = UserProfile.objects.filter(user=user).first()

    if profile:
        return profile.role

    return None


# USER REGISTRATION
class UserRegView(APIView):
    authentication_classes = []

    def post(self, request):
        serializer = ComplaintUserSerializer(data=request.data)

        if serializer.is_valid():
            user = serializer.save()

            UserProfile.objects.create(
                user=user,
                role='Citizen'
            )

            token = Token.objects.create(user=user)

            return Response(
                {"token": token.key},
                status=status.HTTP_201_CREATED
            )

        return Response(serializer.errors, status=400)


# USER LOGIN
class UserLoginView(APIView):
    authentication_classes = []

    def post(self, request):
        serializer = UserLoginSerializer(data=request.data)

        if serializer.is_valid():
            username = serializer.validated_data['username']
            password = serializer.validated_data['password']

            user = authenticate(
                username=username,
                password=password
            )

            if user:
                token, created = Token.objects.get_or_create(user=user)
                return Response({"token": token.key})

            return Response(
                {"error": "Invalid username or password"},
                status=400
            )

        return Response(serializer.errors, status=400)


# COMPLAINT LIST AND CREATE
class ComplaintListView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        role = get_user_role(request.user)

        if role == 'Main Admin':
            complaints = Complaint.objects.all()

        elif role == 'Department Admin':
            profile = UserProfile.objects.get(user=request.user)

            if profile.department is None:
                return Response(
                    {"error": "Department not assigned"},
                    status=403
                )

            complaints = Complaint.objects.filter(
                department=profile.department
            )

        elif role == 'Citizen':
            complaints = Complaint.objects.filter(user=request.user)

        else:
            return Response({"error": "Invalid user role"}, status=403)

        serializer = ComplaintSerializer(complaints, many=True)
        return Response(serializer.data)

    def post(self, request):
        role = get_user_role(request.user)

        if role != 'Citizen':
            return Response(
                {"error": "Only Citizens can submit complaints"},
                status=403
            )

        serializer = ComplaintSerializer(data=request.data)

        if serializer.is_valid():
            category = serializer.validated_data['category']

            departments = {
                'Road': 'Road Department',
                'Water': 'Water Department',
                'Waste': 'Waste Management Department',
                'Drainage': 'Drainage Department',
                'Streetlight': 'Streetlight Department',
                'Electricity': 'Electricity Department',
                'Other': 'General Department'
            }

            department = Department.objects.filter(
                name=departments[category]
            ).first()

            if not department:
                return Response(
                    {"error": "Department not found"},
                    status=400
                )

            serializer.save(
                user=request.user,
                department=department
            )

            return Response(serializer.data, status=201)

        return Response(serializer.errors, status=400)


# COMPLAINT DETAILS
class ComplaintDetailsView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        role = get_user_role(request.user)
        complaint = Complaint.objects.filter(pk=pk).first()

        if complaint is None:
            return Response({"error": "Complaint not found"}, status=404)

        if role == 'Citizen' and complaint.user_id != request.user.id:
            return Response({"error": "Permission denied"}, status=403)

        elif role == 'Department Admin':
            profile = UserProfile.objects.get(user=request.user)

            if profile.department_id != complaint.department_id:
                return Response({"error": "Permission denied"}, status=403)

        elif role != 'Main Admin' and role != 'Citizen':
            return Response({"error": "Permission denied"}, status=403)

        serializer = ComplaintSerializer(complaint)
        return Response(serializer.data)

    
    def put(self, request, pk):
        role = get_user_role(request.user)

        if role not in ['Main Admin', 'Department Admin']:
            return Response({"error": "Permission denied"}, status=403)

        complaint = Complaint.objects.filter(pk=pk).first()

        if complaint is None:
            return Response({"error": "Complaint not found"}, status=404)

        if role == 'Department Admin':
            profile = UserProfile.objects.get(user=request.user)

            if profile.department_id != complaint.department_id:
                return Response({"error": "Permission denied"}, status=403)

        new_status = request.data.get('status', complaint.status)
        new_priority = request.data.get('priority', complaint.priority)
        new_deadline = request.data.get('deadline', complaint.deadline)

        if new_status not in ['Pending', 'In Progress', 'Resolved']:
            return Response({"error": "Invalid status"}, status=400)

        if new_priority not in ['Low', 'Medium', 'High']:
            return Response({"error": "Invalid priority"}, status=400)

        old_status = complaint.status

        complaint.status = new_status
        complaint.priority = new_priority
        complaint.deadline = new_deadline

        complaint.save()

        if old_status != complaint.status:
            Notification.objects.create(
                user=complaint.user,
                complaint=complaint,
                message=f"Your complaint status changed to {complaint.status}")

        serializer = ComplaintSerializer(complaint)
        return Response(serializer.data)


    def delete(self, request, pk):
        role = get_user_role(request.user)
        complaint = Complaint.objects.filter(pk=pk).first()

        if complaint is None:
            return Response({"error": "Complaint not found"}, status=404)

        if role == 'Citizen':
            if complaint.user_id != request.user.id:
                return Response({"error": "Permission denied"}, status=403)

        elif role != 'Main Admin':
            return Response({"error": "Permission denied"}, status=403)

        complaint.delete()

        return Response(
            {"message": "Deleted successfully"},
            status=status.HTTP_204_NO_CONTENT
        )


# DEPARTMENT MANAGEMENT
class DepartmentView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        departments = Department.objects.all()
        serializer = DepartmentSerializer(departments, many=True)
        return Response(serializer.data)

    def post(self, request):
        if get_user_role(request.user) != 'Main Admin':
            return Response({"error": "Main Admin only"}, status=403)

        serializer = DepartmentSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=201)

        return Response(serializer.errors, status=400)


# DEPARTMENT COMPLAINTS
class DepartmentComplaintsView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        role = get_user_role(request.user)

        if role == 'Main Admin':
            complaints = Complaint.objects.filter(department_id=pk)

        elif role == 'Department Admin':
            profile = UserProfile.objects.get(user=request.user)

            if profile.department_id != pk:
                return Response({"error": "Permission denied"}, status=403)

            complaints = Complaint.objects.filter(
                department=profile.department
            )

        else:
            return Response({"error": "Permission denied"}, status=403)

        serializer = ComplaintSerializer(complaints, many=True)
        return Response(serializer.data)


# FEEDBACK
class FeedbackView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        feedback = Feedback.objects.filter(user=request.user)
        serializer = FeedbackSerializer(feedback, many=True)
        return Response(serializer.data)

    def post(self, request):
        if get_user_role(request.user) != 'Citizen':
            return Response(
                {"error": "Only Citizens can submit feedback"},
                status=403
            )

        serializer = FeedbackSerializer(data=request.data)

        if serializer.is_valid():
            complaint = serializer.validated_data['complaint']

            if complaint.user_id != request.user.id:
                return Response(
                    {"error": "You can only give feedback for your complaints"},
                    status=403
                )

            serializer.save(user=request.user)
            return Response(serializer.data, status=201)

        return Response(serializer.errors, status=400)


# MAIN DASHBOARD
class DashboardView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if get_user_role(request.user) != 'Main Admin':
            return Response({"error": "Main Admin only"}, status=403)

        total = Complaint.objects.count()
        pending = Complaint.objects.filter(status='Pending').count()
        resolved = Complaint.objects.filter(status='Resolved').count()

        return Response({
            "total_complaints": total,
            "pending_complaints": pending,
            "resolved_complaints": resolved
        })


class ReportsView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if get_user_role(request.user) != 'Main Admin':
            return Response({"error": "Main Admin only"}, status=403)

        total = Complaint.objects.count()

        department_reports = Department.objects.annotate(
            total_complaints=Count('complaint')
        ).values('name', 'total_complaints')

        category_reports = Complaint.objects.values(
            'category'
        ).annotate(
            total_complaints=Count('id')
        )

        status_reports = Complaint.objects.values(
            'status'
        ).annotate(
            total_complaints=Count('id')
        )

        return Response({
            "total_complaints": total,
            "department_wise": list(department_reports),
            "category_wise": list(category_reports),
            "status_wise": list(status_reports)
        })



# NOTIFICATIONS
class NotificationView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        notifications = Notification.objects.filter(user=request.user)
        serializer = NotificationSerializer(notifications, many=True)
        return Response(serializer.data)

    def put(self, request, pk):
        notification = Notification.objects.filter(
            pk=pk,
            user=request.user
        ).first()

        if notification is None:
            return Response(
                {"error": "Notification not found"},
                status=404
            )

        notification.is_read = True
        notification.save()

        return Response({"message": "Notification marked as read"})


# DEPARTMENT DASHBOARD
class DepartmentDashboardView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        role = get_user_role(request.user)

        if role == 'Department Admin':
            profile = UserProfile.objects.get(user=request.user)

            if profile.department_id != pk:
                return Response({"error": "Permission denied"}, status=403)

        elif role != 'Main Admin':
            return Response({"error": "Permission denied"}, status=403)

        total = Complaint.objects.filter(department_id=pk).count()
        pending = Complaint.objects.filter(
            department_id=pk,
            status='Pending'
        ).count()
        resolved = Complaint.objects.filter(
            department_id=pk,
            status='Resolved'
        ).count()

        return Response({
            "total_complaints": total,
            "pending_complaints": pending,
            "resolved_complaints": resolved
        })


# COMPLAINT FILTER
class ComplaintFilterView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        role = get_user_role(request.user)

        if role == 'Main Admin':
            complaints = Complaint.objects.all()

        elif role == 'Department Admin':
            profile = UserProfile.objects.get(user=request.user)

            if profile.department is None:
                return Response(
                    {"error": "Department not assigned"},
                    status=403
                )

            complaints = Complaint.objects.filter(
                department=profile.department
            )

        elif role == 'Citizen':
            complaints = Complaint.objects.filter(user=request.user)

        else:
            return Response({"error": "Invalid user role"}, status=403)

        category = request.GET.get('category')
        complaint_status = request.GET.get('status')

        if category:
            complaints = complaints.filter(category=category)

        if complaint_status:
            complaints = complaints.filter(status=complaint_status)

        serializer = ComplaintSerializer(complaints, many=True)
        return Response(serializer.data)



class LocationView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, pk=None):
        if pk:
            location = Location.objects.filter(id=pk).first()

            if location is None:
                return Response(
                    {"error": "Location not found"},
                    status=404
                )

            serializer = LocationSerializer(location)

        else:
            locations = Location.objects.all()
            serializer = LocationSerializer(locations, many=True)

        return Response(serializer.data)

    def post(self, request):
        if get_user_role(request.user) != 'Main Admin':
            return Response({"error": "Main Admin only"}, status=403)

        serializer = LocationSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=201)

        return Response(serializer.errors, status=400)

    def put(self, request, pk):
        if get_user_role(request.user) != 'Main Admin':
            return Response({"error": "Main Admin only"}, status=403)

        location = Location.objects.get(id=pk)
        serializer = LocationSerializer(location, data=request.data)

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)

        return Response(serializer.errors, status=400)

    def delete(self, request, pk):
        if get_user_role(request.user) != 'Main Admin':
            return Response({"error": "Main Admin only"}, status=403)

        location = Location.objects.get(id=pk)
        location.delete()
        return Response(status=204)
