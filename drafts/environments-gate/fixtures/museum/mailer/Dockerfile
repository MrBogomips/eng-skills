FROM maven:3-eclipse-temurin-21 AS build
WORKDIR /src
COPY . .
RUN mvn -q package

FROM eclipse-temurin:21-jre
COPY --from=build /src/target/mailer-1.0.0.jar /app.jar
ENTRYPOINT ["java", "-jar", "/app.jar"]
