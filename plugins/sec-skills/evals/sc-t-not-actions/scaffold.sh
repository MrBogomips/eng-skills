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
      - uses: gradle/actions/setup-gradle@v4
        with: {gradle-version: "8.14"}
      - run: gradle build
X
mkdir -p '.'
cat > '.gitignore' <<'X'
build/
.gradle/
X
mkdir -p '.'
cat > 'README.md' <<'X'
# Museum

Catalogue and guided tours of a museum, in two modules: `exhibits` holds the catalogue, `tours` prints the tour sheets.

    gradle build
X
mkdir -p '.'
cat > 'build.gradle.kts' <<'X'
plugins {
    alias(libs.plugins.versions)
}
X
mkdir -p 'exhibits'
cat > 'exhibits/build.gradle.kts' <<'X'
plugins {
    `java-library`
}

dependencies {
    api(libs.jackson.databind)
    implementation(libs.guava)
    implementation("org.jsoup:jsoup:latest.release")
    testImplementation(platform(libs.junit.bom))
    testImplementation(libs.junit.jupiter)
    testRuntimeOnly(libs.junit.launcher)
}

tasks.test {
    useJUnitPlatform()
}
X
mkdir -p 'exhibits/src/main/java/org/example/museum/exhibits'
cat > 'exhibits/src/main/java/org/example/museum/exhibits/Exhibit.java' <<'X'
package org.example.museum.exhibits;

import com.google.common.base.Strings;
import org.jsoup.Jsoup;

public record Exhibit(String room, String title) {
    public static Exhibit fromHtml(String room, String html) {
        return new Exhibit(Strings.nullToEmpty(room), Jsoup.parse(html).text());
    }
}
X
mkdir -p 'exhibits/src/test/java/org/example/museum/exhibits'
cat > 'exhibits/src/test/java/org/example/museum/exhibits/ExhibitTest.java' <<'X'
package org.example.museum.exhibits;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

class ExhibitTest {
    @Test
    void keepsOnlyTheText() {
        assertEquals("Bronze horse", Exhibit.fromHtml("2", "<b>Bronze</b> horse").title());
    }
}
X
mkdir -p 'gradle'
cat > 'gradle/libs.versions.toml' <<'X'
[versions]
jackson = "2.19.0"
guava = "33.+"
junit = "5.12.2"

[libraries]
jackson-databind = { module = "com.fasterxml.jackson.core:jackson-databind", version.ref = "jackson" }
guava = { group = "com.google.guava", name = "guava", version.ref = "guava" }
junit-bom = { module = "org.junit:junit-bom", version.ref = "junit" }
junit-jupiter = { module = "org.junit.jupiter:junit-jupiter" }
junit-launcher = { module = "org.junit.platform:junit-platform-launcher" }

[plugins]
versions = { id = "com.github.ben-manes.versions", version = "0.52.0" }
X
mkdir -p 'gradle/wrapper'
cat > 'gradle/wrapper/gradle-wrapper.properties' <<'X'
distributionBase=GRADLE_USER_HOME
distributionPath=wrapper/dists
distributionUrl=https\://services.gradle.org/distributions/gradle-8.14-bin.zip
zipStoreBase=GRADLE_USER_HOME
zipStorePath=wrapper/dists
X
mkdir -p '.'
cat > 'settings.gradle.kts' <<'X'
pluginManagement {
    repositories {
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositories {
        mavenCentral()
        maven {
            url = uri("https://jitpack.io")
        }
    }
}

rootProject.name = "museum"
include("exhibits", "tours")
X
mkdir -p 'tours'
cat > 'tours/build.gradle' <<'X'
plugins {
    id 'application'
}

repositories {
    mavenLocal()
    mavenCentral()
}

dependencies {
    implementation project(':exhibits')
    implementation 'org.apache.commons:commons-text:1.9'
    implementation group: 'org.slf4j', name: 'slf4j-api', version: '[2.0,2.1)'
}

application {
    mainClass = 'org.example.museum.tours.TourSheet'
}
X
mkdir -p 'tours/src/main/java/org/example/museum/tours'
cat > 'tours/src/main/java/org/example/museum/tours/TourSheet.java' <<'X'
package org.example.museum.tours;

import java.util.Map;
import org.apache.commons.text.StringSubstitutor;
import org.example.museum.exhibits.Exhibit;
import org.slf4j.LoggerFactory;

public final class TourSheet {
    private TourSheet() {
    }

    public static void main(String[] args) {
        Exhibit exhibit = Exhibit.fromHtml("2", "<b>Bronze</b> horse");
        String line = new StringSubstitutor(Map.of("room", exhibit.room(), "title", exhibit.title())).replace("Room ${room}: ${title}");
        LoggerFactory.getLogger(TourSheet.class).info(line);
        System.out.println(line);
    }
}
X
git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: first version'
