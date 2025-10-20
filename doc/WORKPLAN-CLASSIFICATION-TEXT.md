# Classification of the text items

## Current system: heuristic

List of regex patterns to apply.  This does find surprisingly much in terms of the narrow list of restaurants we have been given, but is sub-optimal, because it would continually need updates for problem websites.

## New system:

1. Pay more attention to basic search rules from IR basics:
    1. Text in tags
    1. Title text
    1. headings
    1. etc.
1. Build the scrpaed metadata more carefully following IR principles.
1. Use fast statistical methods to classify the texts originally
    1. Refine these, if needed with NLP, methods, to provide clean metadata after scrape
1. For hard cases, engineer a prompt with the metadata to Claude Sonnet 4.5 to get a 99% accurate answer

