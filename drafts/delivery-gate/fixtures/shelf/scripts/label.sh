#!/bin/sh
set -eu
case "$TEXT" in
  *crash*|*error*) gh issue edit "$NUMBER" --add-label bug ;;
  *) gh issue edit "$NUMBER" --add-label question ;;
esac
