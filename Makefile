clean-pycache:
	find . -type d -name "__pycache__" -exec rm -r {} +

tree:
	tree -I "__pycache__|.git|.venv|data|faiss_index|*.pyc"

clean-faiss_index:
	rm -rf faiss_index

clean-data:
	rm -rf data