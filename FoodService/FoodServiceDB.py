import datetime

from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.orm import declarative_base, relationship

from local_services import database

Base = declarative_base()
engine, session = database("food.sqlite")


class Restaurant(Base):
    __tablename__ = "restaurant"
    room_id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)


class Menu(Base):
    __tablename__ = "menu"
    id = Column(Integer, primary_key=True)
    item = Column(String, nullable=False)
    restaurant_id = Column(Integer, ForeignKey("restaurant.room_id"))
    restaurant = relationship("Restaurant", back_populates="menu")


class Review(Base):
    __tablename__ = "review"
    id = Column(Integer, primary_key=True)
    review = Column(String, nullable=False)
    user_id = Column(String, nullable=False)
    restaurant_id = Column(Integer, ForeignKey("restaurant.room_id"))
    timestamp = Column(
        String,
        nullable=False,
        default=lambda: datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )
    rating = Column(Integer, nullable=False, default=5)
    restaurant = relationship("Restaurant", back_populates="review")


Restaurant.menu = relationship("Menu", order_by=Menu.id, back_populates="restaurant")
Restaurant.review = relationship(
    "Review", order_by=Review.id, back_populates="restaurant"
)


class Reservation(Base):
    __tablename__ = "reservation"
    id = Column(Integer, primary_key=True)
    user_id = Column(String, nullable=False)
    restaurant_id = Column(Integer, ForeignKey("restaurant.room_id"))
    timestamp = Column(
        String,
        nullable=False,
        default=lambda: datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )


Base.metadata.create_all(engine)


def create_restaurant(name):
    restaurant = Restaurant(name=name)
    session.add(restaurant)
    session.commit()
    return restaurant.room_id


def get_restaurant_by_id(room_id):
    return session.query(Restaurant).filter_by(room_id=room_id).first()


def get_restaurants():
    return session.query(Restaurant).all()


def get_reviews(room_id):
    return session.query(Review).filter_by(restaurant_id=room_id).all()


def create_review(review_text, user_id, room_id, rating: int):
    review = Review(
        review=review_text, user_id=user_id, restaurant_id=room_id, rating=rating
    )
    session.add(review)
    session.commit()


def create_reservation(user_id, restaurant_id):
    r = Reservation(user_id=user_id, restaurant_id=restaurant_id)
    session.add(r)
    session.commit()
    return r.id


def get_reservations_for_restaurant(restaurant_id):
    return session.query(Reservation).filter_by(restaurant_id=restaurant_id).all()
