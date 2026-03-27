1. Create a virtual environment
```
python3 -m venv env
```

2. Install requirements and dependencies
```
pip3 install -r requirements.txt
```

3. Run the BIM Microservice
```
python3 -m BIM.test
```

4. Run BIM microservice
```
uvicorn BIM.main:app --reload
```
5. Run QA report Main 
```
python -m BIM.qa_main
```

6. Run QA report test
```
python -m pytest BIM/test_qa.py 
```

7. Run QTO report 
```
python test.main
```