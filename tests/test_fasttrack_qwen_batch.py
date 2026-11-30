#!/usr/bin/env python3
import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

FILE=Path(__file__).resolve().parents[1]/"tools"/"fasttrack_qwen_batch.py"
spec=importlib.util.spec_from_file_location("qwen_batch",FILE)
engine=importlib.util.module_from_spec(spec)
spec.loader.exec_module(engine)

class FastTrackTests(unittest.TestCase):
    def row(self,id="rec-01"):
        return {"id":id,"sourceLocale":"it","task":"Scrivi un testo originale e verificabile sulla storia dell'evento.",
                "evidence":[{"url":"https://example.org/storia","text":"Una fonte documentale dettagliata verificata che contiene informazioni sufficienti per elaborare una bozza sulla storia."}]}
    def model(self):
        return Mock(create_chat_completion=Mock(return_value={
            "choices":[{"message":{"content":"Un testo informativo scritto usando esclusivamente le informazioni disponibili nella documentazione originale. "*4}}]}))
    def test_batch_and_resume(self):
        rows=[self.row(f"rec-{i:02d}") for i in range(10)]
        m=self.model()
        outputs=list(engine.generate(rows,{},m,5))
        self.assertEqual(len(outputs),5)
        self.assertEqual(len(outputs[-1][0]["records"]),5)
        self.assertTrue(all(not x["verified"] and not x["published"] for x in outputs[-1][0]["records"]))
        later=list(engine.generate(rows,outputs[-1][0],m,5))
        self.assertEqual(len(later),5)
        self.assertEqual(len(later[-1][0]["records"]),10)
    def test_rejects_duplicate_and_unfounded(self):
        with self.assertRaises(ValueError):
            engine.validate_inputs({"records":[self.row(),self.row()]})
        with self.assertRaises(ValueError):
            engine.validate_inputs({"records":[{**self.row(),"evidence":[]}]})
    def test_no_overwrite_when_evidence_changed(self):
        original=self.row()
        previous=list(engine.generate([original],{},self.model(),1))[-1][0]
        changed={**original,"task":original["task"]+" New"}
        with self.assertRaises(ValueError):
            list(engine.generate([changed],previous,self.model(),1))

if __name__=="__main__":
    unittest.main()
