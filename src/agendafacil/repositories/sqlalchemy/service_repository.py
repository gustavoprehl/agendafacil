from sqlalchemy import select
from sqlalchemy.orm import Session

from agendafacil.domain.entities import Service
from agendafacil.repositories.sqlalchemy.errors import translate_db_errors
from agendafacil.repositories.sqlalchemy.models import ServiceModel


def _to_entity(model: ServiceModel) -> Service:
    return Service(
        id=model.id,
        name=model.name,
        description=model.description,
        price=model.price,
        duration_minutes=model.duration_minutes,
    )


class SqlAlchemyServiceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    @translate_db_errors
    def list_all(self) -> list[Service]:
        models = self._session.scalars(select(ServiceModel).order_by(ServiceModel.id))
        return [_to_entity(m) for m in models]

    @translate_db_errors
    def get_by_id(self, service_id: int) -> Service | None:
        model = self._session.get(ServiceModel, service_id)
        return _to_entity(model) if model else None

    @translate_db_errors
    def add(self, service: Service) -> Service:
        model = ServiceModel(
            name=service.name,
            description=service.description,
            price=service.price,
            duration_minutes=service.duration_minutes,
        )
        self._session.add(model)
        self._session.flush()
        return _to_entity(model)
