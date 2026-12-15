from django.contrib.auth.hashers import make_password
from django.db import models
from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.fields import empty
from rest_framework.response import Response
from rest_framework.views import APIView

from . import models as domain
from .permissions import IsAdministrator


RESOURCES = {
    'users': (domain.User, ('username', 'email', 'name', 'is_active', 'is_restricted')),
    'languages': (domain.Language, ('name', 'code')),
    'levels': (domain.Level, ('language', 'code', 'name', 'description', 'display_order')),
    'units': (domain.Unit, ('level', 'title', 'order_index', 'objective')),
    'vocabulary-lessons': (domain.VocabularyLesson, ('unit', 'title', 'order_index', 'learning_objective')),
    'grammar-lessons': (domain.GrammarLesson, ('unit', 'title', 'order_index', 'learning_objective')),
    'roleplay-lessons': (domain.RoleplayLesson, ('unit', 'title', 'order_index', 'learning_objective', 'roleplay_scenario')),
    'roleplay-scenarios': (domain.RoleplayScenario, ('scenario_title', 'character_role', 'roleplay_context')),
    'diagnostic-exams': (domain.DiagnosticExam, ('language', 'max_score', 'passing_score')),
    'unit-exams': (domain.UnitExam, ('unit', 'max_score', 'passing_score')),
    'questions': (domain.Question, ('exam', 'question_text', 'order_index')),
    'options': (domain.Option, ('question', 'text', 'correct')),
}


def admin_profile(user):
    profile, _ = domain.Administrator.objects.get_or_create(
        user=user,
        defaults={'department': 'Departamento de Lenguas Extranjeras', 'association': 'Universidad Nacional de Colombia'},
    )
    return profile


class AdminCrudView(APIView):
    permission_classes = [IsAdministrator]

    def get_resource(self, resource):
        if resource not in RESOURCES:
            return None, None
        return RESOURCES[resource]

    def make_serializer(self, model, field_names, *, instance=None, data=empty, partial=False, many=False):
        owners = tuple(name for name in ('created_by', 'created_by_admin', 'admin') if name in {f.name for f in model._meta.fields})
        Meta = type('Meta', (), {'model': model, 'fields': ('id', *field_names, *owners)})
        serializer_type = type(f'{model.__name__}AdminSerializer', (serializers.ModelSerializer,), {'Meta': Meta})
        return serializer_type(instance, data=data, partial=partial, many=many)

    def get(self, request, resource, pk=None):
        model, fields = self.get_resource(resource)
        if model is None:
            return Response({'detail': 'Recurso no encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        queryset = model.objects.all().order_by('pk')
        if pk is not None:
            obj = get_object_or_404(queryset, pk=pk)
            return Response(self.make_serializer(model, fields, instance=obj).data)
        return Response(self.make_serializer(model, fields, instance=queryset, many=True).data)

    def post(self, request, resource, pk=None):
        model, fields = self.get_resource(resource)
        if model is None:
            return Response({'detail': 'Recurso no encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        payload = request.data.copy()
        if 'created_by_admin' in [f.name for f in model._meta.fields]:
            payload['created_by_admin'] = admin_profile(request.user).pk
        if model is domain.Language:
            payload['created_by'] = admin_profile(request.user).pk
        if model is domain.RoleplayScenario:
            payload['admin'] = admin_profile(request.user).pk
        if model in (domain.DiagnosticExam, domain.UnitExam):
            payload['created_by'] = admin_profile(request.user).pk
        if model is domain.User:
            password = payload.pop('password', None)
            payload['is_staff'] = False
            serializer = self.make_serializer(model, fields, data=payload)
            serializer.is_valid(raise_exception=True)
            instance = serializer.save()
            if password:
                instance.password = make_password(password)
                instance.save(update_fields=['password'])
            return Response(self.make_serializer(model, fields, instance=instance).data, status=status.HTTP_201_CREATED)
        serializer = self.make_serializer(model, fields, data=payload)
        serializer.is_valid(raise_exception=True)
        return Response(self.make_serializer(model, fields, instance=serializer.save()).data, status=status.HTTP_201_CREATED)

    def put(self, request, resource, pk=None):
        return self._update(request, resource, pk, partial=False)

    def patch(self, request, resource, pk=None):
        return self._update(request, resource, pk, partial=True)

    def _update(self, request, resource, pk, partial):
        model, fields = self.get_resource(resource)
        if model is None:
            return Response({'detail': 'Recurso no encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        obj = get_object_or_404(model, pk=pk)
        payload = request.data.copy()
        password = payload.pop('password', None)
        serializer = self.make_serializer(model, fields, instance=obj, data=payload, partial=partial)
        serializer.is_valid(raise_exception=True)
        obj = serializer.save()
        if model is domain.User and password:
            obj.set_password(password)
            obj.save(update_fields=['password'])
        return Response(self.make_serializer(model, fields, instance=obj).data)

    def delete(self, request, resource, pk=None):
        model, _ = self.get_resource(resource)
        if model is None:
            return Response({'detail': 'Recurso no encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        obj = get_object_or_404(model, pk=pk)
        obj.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
