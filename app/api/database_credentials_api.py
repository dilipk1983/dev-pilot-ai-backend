from typing import List
from fastapi import APIRouter, Depends, status
from app.services.database_credentials_service import DatabaseCredentialsService
from app.schemas.database_credentials import (
    DatabaseCredentialCreate,
    DatabaseCredentialOut,
    DatabaseCredentialUpdate,
)

router = APIRouter(
    prefix="/api/dbcredentials",
    tags=["database-credentials"],
    dependencies=[Depends(DatabaseCredentialsService)],
)


@router.get("", response_model=List[DatabaseCredentialOut])
def get_credentials(database_credential_service: DatabaseCredentialsService = Depends(DatabaseCredentialsService)):
    return database_credential_service.get_credentials()


@router.post("/add", response_model=DatabaseCredentialOut)
def add_credential(payload: DatabaseCredentialCreate,
                   database_credential_service: DatabaseCredentialsService = Depends(DatabaseCredentialsService),):
    return database_credential_service.add_credential(payload)
       


@router.put("/update/{credential_id}", response_model=DatabaseCredentialOut,)
def update_credential(credential_id: int,
                      payload: DatabaseCredentialUpdate,
                      database_credential_service: DatabaseCredentialsService = Depends(DatabaseCredentialsService),):
    return database_credential_service.update_credential(credential_id, payload)

@router.delete("/delete/{credential_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_credential(credential_id: int,
                      database_credential_service: DatabaseCredentialsService = Depends(DatabaseCredentialsService),):
    return database_credential_service.delete_credential(credential_id)

   
