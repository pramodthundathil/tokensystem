from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from drf_spectacular.utils import extend_schema, OpenApiResponse
from .serializers import CustomTokenObtainPairSerializer

@extend_schema(
    summary="Login and Obtain JWT Tokens",
    description="Authenticates a user with username and password and returns JWT Access and Refresh tokens. Also returns the user's role and user ID in the response body.",
    responses={
        200: CustomTokenObtainPairSerializer,
        401: OpenApiResponse(description="Unauthorized - Invalid credentials"),
    },
    tags=["Authentication"],
)
class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer

@extend_schema(
    summary="Refresh JWT Token",
    description="Takes a refresh type JSON web token and returns a new access type JSON web token if the refresh token is valid.",
    tags=["Authentication"],
)
class CustomTokenRefreshView(TokenRefreshView):
    pass


