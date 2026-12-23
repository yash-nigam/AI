# pip install sentence-transformers
from sentence_transformers import SentenceTransformer
from numpy import dot
from numpy.linalg import norm

print("GOAL: Show how a computer can tell if two sentences MEAN the same thing,")
print("      even when they use different words. This is the core idea behind RAG search.\n")

# 1. Load the model (turns text into numbers)
print("STEP 1: Loading the embedding model 'all-MiniLM-L6-v2'...")
print("        This model has learned from millions of sentences how to turn")
print("        text into a list of numbers that captures its MEANING.")

# ---------------------------------------------------------------------------
# WHAT KIND OF MODEL IS THIS?
# all-MiniLM-L6-v2 is NOT a Large Language Model (LLM).
# It is a SENTENCE EMBEDDING model: a small Transformer ENCODER (BERT family).
#
#   Embedding model (this one)          vs   LLM (GPT, Claude, Llama)
#   ---------------------------------        ---------------------------------
#   Job: turns text -> numbers (vector)      Job: writes new text
#   Output: fixed 384 numbers                Output: words, one token at a time
#   Encoder: reads whole sentence at         Decoder: predicts the next word,
#            once, in both directions                 left to right
#   Size: ~22 million params, 6 layers       Size: billions of params
#   Trained on sentence pairs: similar       Trained to predict the next word
#     pulled together, different apart         on huge amounts of text
#   Runs fast on a laptop CPU                Usually needs GPUs / an API
#
# HOW IT TURNS A SENTENCE INTO NUMBERS:
#   1. Split text into word-pieces (tokens)
#   2. 6 Transformer layers build a meaning-aware vector for each token
#   3. Average all token vectors -> one 384-number vector for the sentence
#   4. Scale it to length 1 (that's why cosine similarity works so cleanly)
#
# WHERE EACH FITS IN RAG:
#   Embedding model = the LIBRARIAN -> finds document pieces matching the question
#   LLM             = the WRITER    -> reads those pieces and writes the answer
#   The embedding model is small and cheap, so it can scan thousands of pieces
#   quickly; only the best few matches go to the more expensive LLM.
# ---------------------------------------------------------------------------
model =SentenceTransformer("all-MiniLM-L6-v2")
print("        Model loaded!\n")


# 2. Function: text -> embedding (prints first 10 numbers)
def get_embedding(text):
    vec = model.encode(text)
    print("   Text      :", text)
    print("   Shape     :", vec.shape, "-> this sentence is now", vec.shape[0], "numbers")
    print("   First 10  :", vec[:10])
    return vec


print("STEP 2: Converting our main sentence into an embedding (a list of numbers).")
print("        Sentences with similar meaning will get similar numbers.")
text = "A cat is sleeping on the couch"
vec = get_embedding(text)
print()


# 3. Compare: similar meaning = high score, unrelated = low score
def cosine(a, b):
    return dot(a, b) / (norm(a) * norm(b))


print("STEP 3: Comparing our sentence with other sentences.")
print("        We use 'cosine similarity' to measure how close two embeddings are:")
print("          close to 1.0 -> same meaning")
print("          close to 0.0 -> unrelated\n")

for other in ["A kitten is napping on the sofa", "The stock market crashed today"]:
    print(f"Comparing with: '{other}'")
    score = cosine(vec, get_embedding(other))
    print(f"   Similarity between '{text}' and '{other}' = {round(float(score), 2)}\n")

print("RESULT: The kitten sentence scores HIGH (same meaning, different words).")
print("        The stock market sentence scores LOW (different meaning).")
print("        In RAG, we use this same trick to find the document chunks that")
print("        best match a user's question, then send them to the LLM to answer.")
