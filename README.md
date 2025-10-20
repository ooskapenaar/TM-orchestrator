# Project to process a Restaurant website

## Table of Contents

- [Project to process a Restaurant website](#project-to-process-a-restaurant-website)
  - [Overview](#overview)
  - [Modus operandi](#modus-operandi)
- [The Task: Building and Enriching Our Restaurant Database](#the-task-building-and-enriching-our-restaurant-database)
  - [**Expected output per restaurant:**](#expected-output-per-restaurant)
- [Solution path 1: simplest](#solution-path-1-simplest)
  - [Proposed Architecture:](#proposed-architecture)
  - [Tech Stack Suggestions:](#tech-stack-suggestions)
  - [Workflow:](#workflow)
  - [Technical Framework:](#technical-framework)
- [Running the system](#running-the-system)
  - [Quick Start ](#quick-start)
- [How caching works](#how-caching-works)
- [Sample Metadata JSON](#sample-metadata-json)

## Overview
The requirement is to build a scraping system, with attached categorisation and classification system for full-text and images.

## Modus operandi
1. Learning task, as much as solving task
1. We're documenting as we go
1. We collect more data than needed so that we can manually test and build a training set as we move forward
1. We use best of breed frameworks for
   * spider
   * etl
   * classification / categorisation
      * visual
      * text
1. We start off using the Anthropic tools since we have a subscription

# The Task: Building and Enriching Our Restaurant Database

Our app relies on a rich and accurate restaurant database. We currently collect most of this information manually from Google Maps, restaurant websites, and other sources. Your task is to show us how you would approach **gathering and structuring this data**, including menus and key attributes.

## **Expected output per restaurant:**

- Three images from the website (food, interior, exterior).
- Food category.
- Reservation available?
    - If yes: which reservation system.
- Guide Michelin stars.
- Gault Millau points.
- Based on the images: evaluate if the food is “creative” (beautiful, minimal, colourful, Instagrammable).

# Solution path 1: simplest
We start by building our own orchestrator rather than using LangChain or n8n. 

* Fixed workflow, no dynamic requirement
* LangChain/n8n add overhead for features you won't use
* Full control over error handling, retries, and state management
* Easier debugging when things go wrong
* Full control to add ML steps
* Better performance for batch processing

## Proposed Architecture:

```
┌─────────────────────────────────────────────┐
│         Orchestrator (Python)               │
│  - Job queue management                     │
│  - State tracking (SQLite/JSON)             │
│  - Error handling & retries                 │
└────────┬────────────────────────────────────┘
         │
         ├─→ Scraper Module
         │   - Crawl website (Playwright/Selenium)
         │   - Extract URLs, images, PDFs
         │   - Respect robots.txt, rate limits
         │
         ├─→ Image Classifier
         │   - Vision API (OpenAI/Anthropic) or local model
         │   - Category assignment
         │   - Confidence scoring
         │
         └─→ Output Generator
             - Organize folder structure
             - Generate JSON metadata
             - Copy/categorize assets
```

## Tech Stack Suggestions:

Orchestrator: Python script with simple state machine
Scraping: Playwright (better than Selenium for modern sites) or BeautifulSoup for simple cases
Image Classification:

API: Claude Vision, GPT-4 Vision
Local: CLIP, ResNet if you want offline


Storage: SQLite for job state, file system for outputs

## Workflow:

Input: Website URL + classification categories
Scrape: Crawl site, download images/PDFs
Classify: Run images through classifier
Organize: Create folder structure with categorized assets
Generate: Create JSON manifest with metadata

## Technical Framework:

* Scale: (PoC) 10-100 websites (Production will be better to use Golang - 1M+)
* Classification: Predefined categories (conf/ontology.json)
* Depth: Assume we only need to crawl to depth 3 (site with more is a `problem sites` or `robot traps`)
* Rate limiting: None

# Running the system

## Quick Start 

  1. Install dependencies

  pip3.11 install --upgrade -r requirements.txt
  playwright install

  2. Create your .env file

  cp .env.example .env

  Edit .env and add your Anthropic API key:

  ANTHROPIC_API_KEY=sk-ant-...your-key-here

  3. Run the orchestrator

  python3.11 -m src.orchestrator

  That's it! The orchestrator will initialize the database, load the 11 restaurants, and process them through the pipeline (though
  scraping/classification are placeholders for now).


# How caching works

  When Classification Cache is Used

  | Mode       | Uses Scrape Cache | Uses Classification Cache | Runs Classification API |
  |------------|-------------------|---------------------------|-------------------------|
  | scrape     | Saves             | N/A                       | ❌ No                    |
  | full       | ✅ Yes (if exists) | ✅ Yes (if exists)         | Only if no cache        |
  | reclassify | ✅ Yes (required)  | ✅ Yes (if exists)         | Only if no cache        |
  | rescrape   | Overwrites        | ✅ Yes (if exists)         | Only if no cache        |

  How to Force Re-classification

  If you want to re-run classification (e.g., testing new prompts):

  ### Delete classification cache to force re-run
  rm output/*/classification_cache.json

  ### Then run reclassify
  `python3.11 -m src.orchestrator --reset --mode reclassify`

  The system will automatically:
  1. Load scrape data from cache (free)
  2. Run Claude Vision API (no cache found)
  3. Save new classification to cache

  Smart Workflow for Cost Savings

  Step 1: Scrape everything once
  `python3.11 -m src.orchestrator --mode scrape`
  **No API costs - just scraping**

  Step 2: Classify once
  `python3.11 -m src.orchestrator --reset --mode full`
    **API costs for classification**
    **Results saved to classification_cache.json**

  Step 3: Iterate on metadata extraction 
  e.g. Edit cuisine_classifier.py or awards_checker.py
  `python3.11 -m src.orchestrator --reset --mode reclassify`
  # No API costs - uses cached classification

  Step 4: Test new classification prompts (if needed)
  e.g. Edit CLASSIFICATION_PROMPT in constants.py
  `rm output/*/classification_cache.json`
  `python3.11 -m src.orchestrator --reset --mode reclassify`
    **API costs for re-classification**

# Sample Metadata JSON

```JSON
{
  "description": "Restaurant metadata extraction results",
  "url": "https://www.thedoldergrand.com/the-restaurant/",
  "images": {
    "food": [
      "output/Dolder_Grand/images/food/image_004_96888f46.jpg"
    ],
    "interior": [
      "output/Dolder_Grand/images/interior/image_005_24307b1c.jpg",
      "output/Dolder_Grand/images/interior/image_007_8414913a.jpg",
      "output/Dolder_Grand/images/interior/image_012_652cb589.jpg"
    ],
    "exterior": [
      "output/Dolder_Grand/images/exterior/image_008_d70f02ac.jpg"
    ]
  },
  "foodCategory": "Swiss",
  "reservation": {
    "available": true,
    "system": ["Tock","Dish"]
  },
  "michelin": {
    "stars": 2
  },
  "gaultMillau": {
    "points": 19
  }
}
```

