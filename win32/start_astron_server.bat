@echo off
title Toontown Afterhours - Astron Server
cd ../astron
astrond --loglevel info config/astrond.yml
pause
