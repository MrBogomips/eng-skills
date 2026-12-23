/** The day a loan is due: three weeks, or one week for a title others are waiting for. */
export function dueDate(lentOn, waiting) {
  const due = new Date(lentOn);
  due.setUTCDate(due.getUTCDate() + (waiting > 0 ? 7 : 21));
  return due.toISOString().slice(0, 10);
}
