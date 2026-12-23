package com.example.notices;

import java.util.Map;

/** What the queue delivers when a firing closes: the share of each member, in cents. */
public record FiringClosed(String firingId, Map<String, Long> shares) {}
