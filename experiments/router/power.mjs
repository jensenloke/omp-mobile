function powerQuery(text) {
  // A closed vocabulary keeps compound tasks, negation and quotes out of
  // the fixed native status lookup. It never constructs a shell command.
  return text.length <= 160 && /\b(?:charging|plugged|charger|unplugged)\b/i.test(text) &&
    /^(?:\b(?:what|is|are|the|this|my|phone|device|it|its|please|now|right|currently|current|check|show|tell|me|and|status|battery|power|charging|charger|connected|plugged|unplugged|in|into|to|a|usb|supply|level|percentage)\b|[ .,?!])+$/i.test(text);
}
export {powerQuery}
