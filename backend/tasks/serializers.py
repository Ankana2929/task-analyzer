from rest_framework import serializers


class TaskSerializer(serializers.Serializer):
    id = serializers.CharField()
    title = serializers.CharField()
    due_date = serializers.CharField()
    estimated_hours = serializers.IntegerField()
    importance = serializers.IntegerField()
    dependencies = serializers.ListField(
        child=serializers.CharField(), required=False
    )

    # validate importance between 1 and 10
    def validate_importance(self, value):
        if value < 1 or value > 10:
            raise serializers.ValidationError(
                "Importance must be between 1 and 10."
            )
        return value

    # validate that hours are not negative
    def validate_estimated_hours(self, value):
        if value < 0:
            raise serializers.ValidationError(
                "Estimated hours cannot be negative."
            )
        return value