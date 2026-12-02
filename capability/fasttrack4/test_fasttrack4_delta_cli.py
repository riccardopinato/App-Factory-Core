#!/usr/bin/env python3
"""Exercise the actual CLI and synthetic comparator without paid models."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from fasttrack4_delta_cli import main
from fasttrack4_delta_benchmark import run_benchmark
from fasttrack4_engine import canonical
from fasttrack4_incremental import FastTrack42
from test_fasttrack4_incremental import fixture


class CliTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.db=self.root/"state.sqlite3"
        self.cache=self.root/"cas"
        self.rows=[fixture(1),fixture(2)]
        self.source=self.root/"normalized.json"
        self.source.write_bytes(canonical(self.rows)+b"\n")

    def invoke(self, command, *args):
        return main(["--db",str(self.db),"--cache",str(self.cache),
                     command,*map(str,args)])

    def test_cli_round_trip_full_snapshot(self):
        result=self.invoke("init","--records",self.source,
                           "--source-revision","source-v1")
        self.assertEqual(result["records"],2)
        c=self.invoke("compile","--limit",100)
        self.assertEqual(c["compiled"],12)
        self.assertEqual(self.invoke("verify","--records",self.source)["verifiedIds"],2)
        self.assertEqual(self.invoke("status")["stagedArtifacts"],12)
        edited=copy.deepcopy(self.rows)
        edited[0]["locales"]["it"]+=" Corrected Italian article."
        with FastTrack42(self.db,self.cache) as engine:
            old=engine.locale_hash("day_00001","it")
        event={"eventId":"edit_1","expectedRevision":1,"sourceRevision":"source-v2",
               "changes":[{"op":"locale","id":"day_00001","locale":"it",
                           "expectedLocaleSha256":old,
                           "value":edited[0]["locales"]["it"]}]}
        events=self.root/"delta.json"
        events.write_bytes(canonical(event)+b"\n")
        receipt=self.invoke("apply","--events",events)
        self.assertEqual(receipt["affectedLocales"],1)
        self.assertEqual(self.invoke("compile","--limit",100)["compiled"],1)
        self.source.write_bytes(canonical(edited)+b"\n")
        self.assertEqual(self.invoke("verify","--records",self.source)["revision"],2)
        self.assertEqual(self.invoke("status")["stagedArtifacts"],12)

    def test_source_only_build_honors_deferred_initial_tasks(self):
        self.invoke("init","--records",self.source,
                    "--source-revision","source-v1","--defer-initial-build")
        self.assertEqual(self.invoke("status")["pending"],{})
        self.assertEqual(self.invoke("compile")["compiled"],0)


class BenchmarkTests(unittest.TestCase):
    def test_independent_comparison_is_selective(self):
        result=run_benchmark(n=120,samples=3)
        self.assertEqual(result["sourceRows"],120)
        self.assertEqual(result["sampleCount"],3)
        self.assertEqual(result["eachEditAffected"],1)
        self.assertEqual(result["eachEditUnchanged"],719)
        self.assertEqual(result["fullSnapshotsIndependentlyVerified"],3)
        self.assertEqual(result["stagedArtifactsGenerated"],3)
        self.assertFalse(result["runtimePublished"])


if __name__=="__main__":
    unittest.main()
