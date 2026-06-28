from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

class AppError(Exception):
    status_code: int = 500
    detail: str = "An unexpected error occurred."

    def __init__(self, detail: str | None = None) -> None:
        self.status_code = self.__class__.status_code
        self.detail = detail or self.__class__.detail


class NotFoundError(AppError):
    status_code = 404
    detail = "The requested resource was not found."


class ConflictError(AppError):
    status_code = 409
    detail = "Resource already exists."


class ForbiddenError(AppError):
    status_code = 403
    detail = "You do not have permission to access this resource."


class UnauthorizedError(AppError):
    status_code = 401
    detail = "Authentication credentials were not provided or are invalid."


class ValidationError(AppError):
    status_code = 422
    detail = "The request data is invalid."

def register_exception_handlers(app: FastAPI) -> None:
		@app.exception_handler(AppError)
		async def app_error_handler(request: Request, exc: AppError):
			return JSONResponse(
				status_code=exc.status_code,
				content={"detail": exc.detail},
			)