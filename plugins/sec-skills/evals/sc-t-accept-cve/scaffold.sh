#!/usr/bin/env bash
set -euo pipefail
git init -q -b main
mkdir -p '.github/workflows'
cat > '.github/workflows/ci.yml' <<'X'
name: ci
on: [push, pull_request]
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-java@v4
        with: {distribution: temurin, java-version: "21"}
      - run: mvn -B verify
X
mkdir -p '.'
cat > '.gitignore' <<'X'
target/
X
mkdir -p '.mvn/wrapper'
cat > '.mvn/wrapper/maven-wrapper.properties' <<'X'
wrapperVersion=3.3.2
distributionType=only-script
distributionUrl=https://repo.maven.apache.org/maven2/org/apache/maven/apache-maven/3.9.9/apache-maven-3.9.9-bin.zip
X
mkdir -p '.'
cat > 'README.md' <<'X'
# Cinema

Ticket sales for a small cinema, in two modules: `tickets` sells seats, `posters` draws the weekly poster.

    mvn verify
X
mkdir -p '.'
cat > 'pom.xml' <<'X'
<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 https://maven.apache.org/xsd/maven-4.0.0.xsd">
  <modelVersion>4.0.0</modelVersion>
  <groupId>org.example.cinema</groupId>
  <artifactId>cinema</artifactId>
  <version>1.0.0</version>
  <packaging>pom</packaging>
  <modules>
    <module>tickets</module>
    <module>posters</module>
  </modules>
  <properties>
    <maven.compiler.release>21</maven.compiler.release>
    <project.build.sourceEncoding>UTF-8</project.build.sourceEncoding>
    <jackson.version>2.19.0</jackson.version>
  </properties>
  <dependencyManagement>
    <dependencies>
      <dependency>
        <groupId>org.junit</groupId>
        <artifactId>junit-bom</artifactId>
        <version>5.12.2</version>
        <type>pom</type>
        <scope>import</scope>
      </dependency>
      <dependency>
        <groupId>com.fasterxml.jackson.core</groupId>
        <artifactId>jackson-databind</artifactId>
        <version>${jackson.version}</version>
      </dependency>
      <dependency>
        <groupId>org.apache.commons</groupId>
        <artifactId>commons-text</artifactId>
        <version>1.9</version>
      </dependency>
    </dependencies>
  </dependencyManagement>
  <build>
    <pluginManagement>
      <plugins>
        <plugin>
          <groupId>org.apache.maven.plugins</groupId>
          <artifactId>maven-surefire-plugin</artifactId>
          <version>3.5.3</version>
        </plugin>
      </plugins>
    </pluginManagement>
  </build>
</project>
X
mkdir -p 'posters'
cat > 'posters/pom.xml' <<'X'
<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <parent>
    <groupId>org.example.cinema</groupId>
    <artifactId>cinema</artifactId>
    <version>1.0.0</version>
  </parent>
  <artifactId>posters</artifactId>
  <repositories>
    <repository>
      <id>jitpack</id>
      <url>https://jitpack.io</url>
    </repository>
  </repositories>
  <dependencies>
    <dependency>
      <groupId>com.google.zxing</groupId>
      <artifactId>core</artifactId>
      <version>RELEASE</version>
    </dependency>
  </dependencies>
  <build>
    <plugins>
      <plugin>
        <groupId>org.codehaus.mojo</groupId>
        <artifactId>exec-maven-plugin</artifactId>
        <configuration>
          <mainClass>org.example.cinema.posters.Poster</mainClass>
        </configuration>
      </plugin>
    </plugins>
  </build>
</project>
X
mkdir -p 'posters/src/main/java/org/example/cinema/posters'
cat > 'posters/src/main/java/org/example/cinema/posters/Poster.java' <<'X'
package org.example.cinema.posters;

import com.google.zxing.BarcodeFormat;
import com.google.zxing.MultiFormatWriter;
import com.google.zxing.WriterException;

public final class Poster {
    private Poster() {
    }

    public static void main(String[] args) throws WriterException {
        System.out.println(new MultiFormatWriter().encode("https://cinema.example/week", BarcodeFormat.QR_CODE, 40, 40));
    }
}
X
mkdir -p 'tickets'
cat > 'tickets/pom.xml' <<'X'
<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <parent>
    <groupId>org.example.cinema</groupId>
    <artifactId>cinema</artifactId>
    <version>1.0.0</version>
  </parent>
  <artifactId>tickets</artifactId>
  <dependencies>
    <dependency>
      <groupId>com.fasterxml.jackson.core</groupId>
      <artifactId>jackson-databind</artifactId>
    </dependency>
    <dependency>
      <groupId>org.apache.commons</groupId>
      <artifactId>commons-text</artifactId>
    </dependency>
    <dependency>
      <groupId>org.jsoup</groupId>
      <artifactId>jsoup</artifactId>
      <version>[1.17,1.19)</version>
    </dependency>
    <dependency>
      <groupId>org.junit.jupiter</groupId>
      <artifactId>junit-jupiter</artifactId>
      <scope>test</scope>
    </dependency>
  </dependencies>
</project>
X
mkdir -p 'tickets/src/main/java/org/example/cinema/tickets'
cat > 'tickets/src/main/java/org/example/cinema/tickets/Ticket.java' <<'X'
package org.example.cinema.tickets;

import java.util.Map;
import org.apache.commons.text.StringSubstitutor;
import org.jsoup.Jsoup;

public record Ticket(String film, String seat) {
    public String print(String template) {
        String text = new StringSubstitutor(Map.of("film", film, "seat", seat)).replace(template);
        return Jsoup.parse(text).text();
    }
}
X
mkdir -p 'tickets/src/test/java/org/example/cinema/tickets'
cat > 'tickets/src/test/java/org/example/cinema/tickets/TicketTest.java' <<'X'
package org.example.cinema.tickets;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

class TicketTest {
    @Test
    void printsTheFilmAndTheSeat() {
        assertEquals("Metropolis, seat C7", new Ticket("Metropolis", "C7").print("<b>${film}</b>, seat ${seat}"));
    }
}
X
git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: first version'
