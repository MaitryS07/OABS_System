"""
Role-Based Access Control (RBAC) permission classes for the OABS system.
"""
from rest_framework.permissions import BasePermission


class IsAdmin(BasePermission):
    """Allow access only to Admin users."""

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == 'ADMIN'
        )


class IsDoctor(BasePermission):
    """Allow access only to Doctor users."""

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == 'DOCTOR'
        )


class IsPatient(BasePermission):
    """Allow access only to Patient users."""

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == 'PATIENT'
        )


class IsPharmacist(BasePermission):
    """Allow access only to Pharmacist users."""

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == 'PHARMACIST'
        )


class IsLabTechnician(BasePermission):
    """Allow access only to Lab Technician users."""

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == 'LAB_TECH'
        )


class IsAdminOrReadOnly(BasePermission):
    """Allow read access to anyone authenticated, write access only to Admin."""

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in ('GET', 'HEAD', 'OPTIONS'):
            return True
        return request.user.role == 'ADMIN'


class IsOwnerOrAdmin(BasePermission):
    """
    Object-level permission: allow access if the user owns the object
    or is an Admin.
    """

    def has_object_permission(self, request, view, obj):
        if request.user.role == 'ADMIN':
            return True
        # Check common owner patterns
        if hasattr(obj, 'user'):
            return obj.user == request.user
        if hasattr(obj, 'patient'):
            return obj.patient == request.user
        return obj == request.user


class IsDoctorOrAdmin(BasePermission):
    """Allow access to Doctors and Admins."""

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role in ('DOCTOR', 'ADMIN')
        )


class IsPharmacistOrAdmin(BasePermission):
    """Allow access to Pharmacists and Admins."""

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role in ('PHARMACIST', 'ADMIN')
        )
