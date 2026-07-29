from local_app import chunk_text, cosine_similarity


def test_chunk_text_keeps_all_content():
    text = "Sentence one. " * 200
    chunks = chunk_text(text, chunk_size=100, overlap=20)
    assert len(chunks) > 1
    assert chunks[0].startswith("Sentence one")
    assert chunks[-1].endswith("one.")


def test_cosine_similarity_is_one_for_same_vector():
    assert abs(cosine_similarity([1.0, 2.0], [1.0, 2.0]) - 1.0) < 1e-9
