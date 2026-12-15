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
    'vocabulary-topics': (domain.VocabularyTopic, ('name', 'word', 'definition', 'example_sentence')),
    'grammar-topics': (domain.GrammarTopic, ('name', 'rule_name', 'structure_formula')),
    'general-topics': (domain.Topic, ('name',)),
    'vocabulary-links': (domain.VocabularyLessonTopic, ('vocabulary_lesson', 'vocabulary_topic')),
    'grammar-links': (domain.GrammarLessonTopic, ('grammar_lesson', 'grammar_topic')),
    'roleplay-links': (domain.RoleplayLessonTopic, ('roleplay_lesson', 'topic')),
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
            result = self.make_serializer(model, fields, instance=obj).data
            result = dict(result)
            result['language_name'] = self.language_name(resource, obj)
            if resource == 'users':
                result['role'] = 'administrator' if obj.is_administrator else 'learner' if obj.is_learner else 'user'
            if resource == 'unit-exams':
                result['unit_title'] = obj.unit.title
                result['level_code'] = obj.unit.level.code
            return Response(result)
        result = self.make_serializer(model, fields, instance=queryset, many=True).data
        if resource in ('units', 'roleplay-scenarios'):
            result = [dict(row, language_name=self.language_name(resource, obj)) for row, obj in zip(result, queryset)]
        if resource == 'users':
            result = [dict(row, role='administrator' if obj.is_administrator else 'learner' if obj.is_learner else 'user') for row, obj in zip(result, queryset)]
        if resource == 'unit-exams':
            result = [dict(row, unit_title=obj.unit.title, level_code=obj.unit.level.code) for row, obj in zip(result, queryset)]
        return Response(result)

    @staticmethod
    def language_name(resource, obj):
        if resource == 'units':
            return obj.level.language.name
        if resource == 'roleplay-scenarios':
            lesson = getattr(obj, 'roleplay_lesson', None)
            if lesson:
                return lesson.unit.level.language.name
        return ''

    def post(self, request, resource, pk=None):
        model, fields = self.get_resource(resource)
        if model is None:
            return Response({'detail': 'Recurso no encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        payload = request.data.copy()
        if 'created_by_admin' in [f.name for f in model._meta.fields]:
            payload['created_by_admin'] = admin_profile(request.user).pk
        if model is domain.Language:
            payload['created_by'] = admin_profile(request.user).pk
        if model in (domain.RoleplayScenario, domain.VocabularyTopic, domain.GrammarTopic, domain.Topic):
            payload['admin'] = admin_profile(request.user).pk
        if model in (domain.DiagnosticExam, domain.UnitExam):
            payload['created_by'] = admin_profile(request.user).pk
        if model is domain.User:
            password = payload.pop('password', None)
            role = payload.pop('role', 'learner')
            payload['is_staff'] = False
            serializer = self.make_serializer(model, fields, data=payload)
            serializer.is_valid(raise_exception=True)
            instance = serializer.save()
            if password:
                instance.password = make_password(password)
                instance.save(update_fields=['password'])
            self.set_user_role(instance, role)
            result = dict(self.make_serializer(model, fields, instance=instance).data, role=role)
            return Response(result, status=status.HTTP_201_CREATED)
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
        role = payload.pop('role', None) if model is domain.User else None
        serializer = self.make_serializer(model, fields, instance=obj, data=payload, partial=partial)
        serializer.is_valid(raise_exception=True)
        obj = serializer.save()
        if model is domain.User and password:
            obj.set_password(password)
            obj.save(update_fields=['password'])
        if model is domain.User and role:
            self.set_user_role(obj, role)
        result = self.make_serializer(model, fields, instance=obj).data
        if model is domain.User:
            result = dict(result, role='administrator' if obj.is_administrator else 'learner' if obj.is_learner else 'user')
        return Response(result)

    @staticmethod
    def set_user_role(user, role):
        if role not in ('learner', 'administrator'):
            raise serializers.ValidationError({'role': 'Selecciona estudiante o administrador.'})
        if role == 'administrator':
            domain.Learner.objects.filter(user=user).delete()
            domain.Administrator.objects.get_or_create(
                user=user,
                defaults={'department': 'Departamento de Lenguas Extranjeras', 'association': 'Universidad Nacional de Colombia'},
            )
            if not user.is_staff:
                user.is_staff = True
                user.save(update_fields=['is_staff'])
        else:
            domain.Administrator.objects.filter(user=user).delete()
            domain.Learner.objects.get_or_create(user=user, defaults={'program': ''})
            if user.is_staff:
                user.is_staff = False
                user.save(update_fields=['is_staff'])

    def delete(self, request, resource, pk=None):
        model, _ = self.get_resource(resource)
        if model is None:
            return Response({'detail': 'Recurso no encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        obj = get_object_or_404(model, pk=pk)
        obj.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
