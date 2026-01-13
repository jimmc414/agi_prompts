-- ============================================================================
-- SNOWFLAKE LEARNING SANDBOX: 05 - Cortex AI Features
-- ============================================================================
-- Use built-in AI/ML capabilities without managing infrastructure
-- LLMs, embeddings, sentiment analysis, and more - all via SQL!
-- ============================================================================

USE DATABASE LEARNING_SANDBOX;
USE SCHEMA RAW;
USE WAREHOUSE LEARNING_WH;


-- ============================================================================
-- PART 1: CORTEX LLM FUNCTIONS
-- ============================================================================

-- Snowflake Cortex provides access to LLMs directly in SQL
-- No API keys, no external services - it just works

-- COMPLETE: Generate text completions
SELECT SNOWFLAKE.CORTEX.COMPLETE(
    'snowflake-arctic-instruct',  -- Model name
    'Explain what a data warehouse is in one sentence:'
) AS RESPONSE;

-- Available models (check docs for current list):
-- 'snowflake-arctic-instruct' - Snowflake's own model
-- 'mistral-large' - Mistral AI
-- 'llama3-70b' - Meta's Llama 3
-- 'claude-3-sonnet' - Anthropic (if enabled)

-- Use with your data: Generate product descriptions
WITH sample_products AS (
    SELECT 'P001' AS SKU, 'Wireless Bluetooth Headphones' AS NAME, 79.99 AS PRICE
    UNION ALL
    SELECT 'P002', 'Mechanical Gaming Keyboard', 149.99
    UNION ALL
    SELECT 'P003', 'USB-C Hub 7-in-1', 45.99
)
SELECT
    SKU,
    NAME,
    PRICE,
    SNOWFLAKE.CORTEX.COMPLETE(
        'snowflake-arctic-instruct',
        'Write a brief 2-sentence product description for: ' || NAME || ' priced at $' || PRICE
    ) AS AI_DESCRIPTION
FROM sample_products;


-- ============================================================================
-- PART 2: SENTIMENT ANALYSIS
-- ============================================================================

-- Analyze sentiment of text data (returns score from -1 to 1)
SELECT SNOWFLAKE.CORTEX.SENTIMENT('I absolutely love this product! Best purchase ever!') AS POSITIVE_EXAMPLE;
SELECT SNOWFLAKE.CORTEX.SENTIMENT('This is the worst experience I have ever had.') AS NEGATIVE_EXAMPLE;
SELECT SNOWFLAKE.CORTEX.SENTIMENT('The product arrived on time.') AS NEUTRAL_EXAMPLE;

-- Analyze customer reviews at scale
WITH sample_reviews AS (
    SELECT 1 AS REVIEW_ID, 'Amazing quality, exceeded my expectations!' AS REVIEW_TEXT
    UNION ALL SELECT 2, 'Product broke after one week. Very disappointed.'
    UNION ALL SELECT 3, 'Decent value for the price. Nothing special.'
    UNION ALL SELECT 4, 'Customer service was incredibly helpful!'
    UNION ALL SELECT 5, 'Shipping took forever and the item was damaged.'
)
SELECT
    REVIEW_ID,
    REVIEW_TEXT,
    SNOWFLAKE.CORTEX.SENTIMENT(REVIEW_TEXT) AS SENTIMENT_SCORE,
    CASE
        WHEN SNOWFLAKE.CORTEX.SENTIMENT(REVIEW_TEXT) > 0.3 THEN 'Positive'
        WHEN SNOWFLAKE.CORTEX.SENTIMENT(REVIEW_TEXT) < -0.3 THEN 'Negative'
        ELSE 'Neutral'
    END AS SENTIMENT_CATEGORY
FROM sample_reviews
ORDER BY SENTIMENT_SCORE DESC;


-- ============================================================================
-- PART 3: TEXT SUMMARIZATION
-- ============================================================================

-- Summarize long text documents
SELECT SNOWFLAKE.CORTEX.SUMMARIZE(
    'Snowflake is a cloud-based data warehousing platform that provides a
    fully managed service for storing and analyzing data. Unlike traditional
    data warehouses, Snowflake separates storage and compute, allowing users
    to scale each independently. This architecture enables multiple users and
    workloads to access the same data simultaneously without performance
    degradation. Snowflake supports structured and semi-structured data,
    including JSON, Avro, and Parquet. The platform offers features like
    Time Travel for accessing historical data, zero-copy cloning for instant
    data copies, and data sharing for securely sharing data with other
    Snowflake accounts. Snowflake runs on major cloud providers including
    AWS, Azure, and Google Cloud Platform.'
) AS SUMMARY;


-- ============================================================================
-- PART 4: TEXT TRANSLATION
-- ============================================================================

-- Translate text between languages
SELECT SNOWFLAKE.CORTEX.TRANSLATE(
    'Hello, how are you today?',
    'en',  -- Source language
    'es'   -- Target language (Spanish)
) AS SPANISH_TRANSLATION;

SELECT SNOWFLAKE.CORTEX.TRANSLATE(
    'Hello, how are you today?',
    'en',
    'fr'   -- French
) AS FRENCH_TRANSLATION;

-- Translate customer feedback from multiple languages
WITH international_feedback AS (
    SELECT 1 AS ID, 'en' AS LANG, 'Great product!' AS FEEDBACK
    UNION ALL SELECT 2, 'es', 'Excelente servicio al cliente'
    UNION ALL SELECT 3, 'de', 'Schnelle Lieferung, danke!'
    UNION ALL SELECT 4, 'fr', 'Très satisfait de mon achat'
)
SELECT
    ID,
    LANG AS ORIGINAL_LANGUAGE,
    FEEDBACK AS ORIGINAL_TEXT,
    CASE
        WHEN LANG != 'en' THEN SNOWFLAKE.CORTEX.TRANSLATE(FEEDBACK, LANG, 'en')
        ELSE FEEDBACK
    END AS ENGLISH_TRANSLATION
FROM international_feedback;


-- ============================================================================
-- PART 5: EMBEDDINGS & VECTOR SEARCH
-- ============================================================================

-- Generate embeddings (vector representations of text)
-- Useful for semantic search, similarity matching, RAG

-- Create embeddings for text
SELECT SNOWFLAKE.CORTEX.EMBED_TEXT_768(
    'snowflake-arctic-embed-m',
    'What is a data warehouse?'
) AS EMBEDDING;

-- Create a table with product embeddings
CREATE OR REPLACE TABLE PRODUCT_EMBEDDINGS AS
WITH products AS (
    SELECT 'P001' AS SKU, 'Wireless noise-canceling headphones for music lovers' AS DESCRIPTION
    UNION ALL SELECT 'P002', 'Ergonomic mechanical keyboard for programmers and gamers'
    UNION ALL SELECT 'P003', 'Portable USB-C docking station for laptop users'
    UNION ALL SELECT 'P004', 'High-resolution webcam for video conferencing'
    UNION ALL SELECT 'P005', 'Smart fitness tracker with heart rate monitoring'
)
SELECT
    SKU,
    DESCRIPTION,
    SNOWFLAKE.CORTEX.EMBED_TEXT_768('snowflake-arctic-embed-m', DESCRIPTION) AS EMBEDDING
FROM products;

-- Semantic search: Find products similar to a query
-- Uses vector distance to find semantically similar items
WITH query_embedding AS (
    SELECT SNOWFLAKE.CORTEX.EMBED_TEXT_768(
        'snowflake-arctic-embed-m',
        'I need something to listen to music while working'
    ) AS QUERY_VECTOR
)
SELECT
    p.SKU,
    p.DESCRIPTION,
    VECTOR_COSINE_SIMILARITY(p.EMBEDDING, q.QUERY_VECTOR) AS SIMILARITY_SCORE
FROM PRODUCT_EMBEDDINGS p, query_embedding q
ORDER BY SIMILARITY_SCORE DESC
LIMIT 3;


-- ============================================================================
-- PART 6: CLASSIFICATION & EXTRACTION
-- ============================================================================

-- Classify text into categories
SELECT SNOWFLAKE.CORTEX.CLASSIFY_TEXT(
    'I need to return this item because it does not fit',
    ['Support Request', 'Product Question', 'Billing Issue', 'Return/Exchange']
) AS CLASSIFICATION;

-- Extract structured data from unstructured text
SELECT SNOWFLAKE.CORTEX.EXTRACT_ANSWER(
    'My name is John Smith and I ordered product SKU-12345 on January 15, 2024. The order total was $299.99 and it was shipped to 123 Main Street.',
    'What is the order total?'
) AS EXTRACTED_ANSWER;

SELECT SNOWFLAKE.CORTEX.EXTRACT_ANSWER(
    'My name is John Smith and I ordered product SKU-12345 on January 15, 2024. The order total was $299.99 and it was shipped to 123 Main Street.',
    'What is the shipping address?'
) AS SHIPPING_ADDRESS;


-- ============================================================================
-- PART 7: BUILDING A SIMPLE RAG SYSTEM
-- ============================================================================

-- RAG (Retrieval Augmented Generation) combines search with LLMs
-- 1. Store documents with embeddings
-- 2. Search for relevant documents
-- 3. Pass context to LLM for answer generation

-- Create a knowledge base table
CREATE OR REPLACE TABLE KNOWLEDGE_BASE (
    DOC_ID INTEGER,
    TITLE VARCHAR(200),
    CONTENT TEXT,
    EMBEDDING VECTOR(FLOAT, 768)
);

-- Insert sample documentation
INSERT INTO KNOWLEDGE_BASE (DOC_ID, TITLE, CONTENT, EMBEDDING)
SELECT 1, 'Return Policy',
    'Products can be returned within 30 days of purchase. Items must be unused and in original packaging. Refunds are processed within 5-7 business days.',
    SNOWFLAKE.CORTEX.EMBED_TEXT_768('snowflake-arctic-embed-m', 'Products can be returned within 30 days of purchase. Items must be unused and in original packaging. Refunds are processed within 5-7 business days.');

INSERT INTO KNOWLEDGE_BASE (DOC_ID, TITLE, CONTENT, EMBEDDING)
SELECT 2, 'Shipping Information',
    'Standard shipping takes 5-7 business days. Express shipping is available for an additional $15 and delivers within 2-3 business days. Free shipping on orders over $50.',
    SNOWFLAKE.CORTEX.EMBED_TEXT_768('snowflake-arctic-embed-m', 'Standard shipping takes 5-7 business days. Express shipping is available for an additional $15 and delivers within 2-3 business days. Free shipping on orders over $50.');

INSERT INTO KNOWLEDGE_BASE (DOC_ID, TITLE, CONTENT, EMBEDDING)
SELECT 3, 'Warranty Terms',
    'All products come with a 1-year manufacturer warranty. Extended warranty can be purchased for 2 additional years. Warranty covers defects in materials and workmanship.',
    SNOWFLAKE.CORTEX.EMBED_TEXT_768('snowflake-arctic-embed-m', 'All products come with a 1-year manufacturer warranty. Extended warranty can be purchased for 2 additional years. Warranty covers defects in materials and workmanship.');

-- RAG Query: Answer questions using the knowledge base
WITH user_question AS (
    SELECT 'How long do I have to return an item?' AS QUESTION
),
question_embedding AS (
    SELECT
        QUESTION,
        SNOWFLAKE.CORTEX.EMBED_TEXT_768('snowflake-arctic-embed-m', QUESTION) AS QUERY_VECTOR
    FROM user_question
),
relevant_docs AS (
    SELECT
        kb.TITLE,
        kb.CONTENT,
        VECTOR_COSINE_SIMILARITY(kb.EMBEDDING, qe.QUERY_VECTOR) AS RELEVANCE
    FROM KNOWLEDGE_BASE kb, question_embedding qe
    ORDER BY RELEVANCE DESC
    LIMIT 2
),
context AS (
    SELECT LISTAGG(CONTENT, '\n\n') AS COMBINED_CONTEXT FROM relevant_docs
)
SELECT
    q.QUESTION,
    SNOWFLAKE.CORTEX.COMPLETE(
        'snowflake-arctic-instruct',
        'Based on the following information, answer the question concisely.\n\n' ||
        'Information:\n' || c.COMBINED_CONTEXT || '\n\n' ||
        'Question: ' || q.QUESTION || '\n\n' ||
        'Answer:'
    ) AS AI_ANSWER
FROM user_question q, context c;


-- ============================================================================
-- EXERCISES
-- ============================================================================

-- EXERCISE 1: Analyze sentiment of TPCH customer comments (C_COMMENT field)
-- Find the 10 most negative and 10 most positive customer comments
-- Your code here:


-- EXERCISE 2: Create embeddings for TPCH part descriptions (P_NAME + P_TYPE)
-- Then search for parts similar to "brass plumbing fixtures"
-- Your code here:


-- EXERCISE 3: Build a simple Q&A system for product information
-- Create a table with 5 products and their descriptions
-- Implement RAG to answer questions about the products
-- Your code here:


-- ============================================================================
-- CLEANUP
-- ============================================================================

-- DROP TABLE PRODUCT_EMBEDDINGS;
-- DROP TABLE KNOWLEDGE_BASE;
