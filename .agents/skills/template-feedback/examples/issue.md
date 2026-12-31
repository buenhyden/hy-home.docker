# [TEMPLATE] The session-start hook always fails on Windows

## Problem

The hook compares the path that Git prints with the one that the shell prints. In Git Bash
the first is `D:/x` and the second `/d/x`, so the hook always ends with "project directory
is not the repository root". The session starts without its notices, and nobody sees why.

## Evidence

Edition v0.9.0, Windows 11, Git Bash. Started by hand, the hook printed the message and
exited with 1. A project made from the template met it at every start of a session.

## Proposal

Turn the path of Git into that of the shell before comparing. A test with two spellings of
one folder would have caught it.

## Not checked

Other shells on Windows, and whether the hook runs at all under PowerShell.
