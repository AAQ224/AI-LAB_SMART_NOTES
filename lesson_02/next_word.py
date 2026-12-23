"""A tiny language model: it learns which word follows which."""

text = """
the cat sat on the mat . the dog sat on the sofa .
the cat likes fish . the dog likes the ball .
a student likes python . a student writes code on the laptop .
the teacher likes clean code . the teacher writes on the board .
the developer writes django code .
the developer builds smart applications .
the yemnak platform uses artificial intelligence .
"""

# 1. Learn
words = text.split()
next_words = {}

for i in range(len(words) - 1):
    word = words[i]

    if word not in next_words:
        next_words[word] = []

    next_words[word].append(words[i + 1])

print("After 'the' I have seen:", next_words["the"])

# 2. Generate
word = "the"
sentence = [word]

for i in range(8):
    if word not in next_words:
        break

    word = max(
        next_words[word],
        key=next_words[word].count
    )

    sentence.append(word)

print(" ".join(sentence))