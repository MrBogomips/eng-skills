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
