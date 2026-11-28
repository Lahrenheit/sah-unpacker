"""Textos en English. Para agregar un idioma: copiar este archivo, traducir los valores
y sumarlo a LANGS en sahtool/i18n.py."""
NAME = 'English'

STR = {'nav_title': 'Folders and files',
 'btn_leer': 'Read',
 'box_files': 'Files',
 'box_dirs': 'Dirs',
 'box_total': 'Total',
 'box_extr': 'Extracted',
 'btn_unpack': 'Unpack',
 'btn_add': 'Add',
 'btn_replace': 'Replace',
 'btn_pack': 'Pack',
 'btn_compact': 'Compact',
 'btn_restore': 'Restore',
 'btn_extract_sel': 'Extract File(s)/Folder(s)',
 'btn_delete': 'Delete File(s)/Folder(s)',
 'tg_nav': 'Folder tree',
 'tg_view': 'Viewer',
 'lang_lbl': 'Language:',
 'search': 'Search:',
 'legend': ' Add / Replace --> goes to the end of the .saf and the .sah points to it (no size limit)\n'
           ' Delete --> removed from the index; the data stays in the .saf until you use Compact\n'
           ' Before the first change data.sah.bak is saved --> Restore brings everything back',
 'col_file': 'File',
 'viewer_hint': 'Select an image (.dds .tga .bmp .png .jpg) or a text file from the list',
 'ign_alpha': 'Ignore transparency (alpha)',
 'loading': 'Loading...',
 'cant_show': 'Cannot display:\n',
 'status_init': "Press 'Read' to open a data.sah.",
 'progress': '%.1f%%  -  %d/%d files  -  %s',
 'link_title': 'Link',
 'link_fail': 'Could not open the browser.',
 'loaded': 'Read: %s   (%s in the .saf)',
 'matches': '%d matches of %d',
 'showing_all': 'Showing all %d records',
 'patched': ' - PATCHED (.bak exists)',
 'need_sah': "First press 'Read' and choose a data.sah.",
 'pick_sah': 'Choose data.sah',
 'ft_all': 'All',
 'unpack_dir': 'Folder to unpack into',
 'unpack_done': 'Unpacking finished !!!\n\n',
 'sel_item': 'Select a file or a folder from the list.',
 'extract_dir': 'Folder to extract to: %s',
 'n_items': '%d items',
 'extract_done': 'Extraction finished !!!\n\n',
 'pack_dir': "Folder to pack (the 'data' folder)",
 'save_sah': 'Save .sah as (the .saf is created next to it)',
 'rep_sel': 'Select a file from the list.',
 'rep_one': 'Select a single file to replace.',
 'rep_isdir': 'That is a folder, choose a file.',
 'rep_pick': 'File that will replace: %s',
 'rep_confirm': 'Replace inside %s:\n'
                '\n'
                '  %s\n'
                '\n'
                'with:\n'
                '\n'
                '  %s\n'
                '\n'
                'The new file is appended to the end of the .saf (the first time data.sah.bak is saved so '
                'you can Restore).\n'
                '\n'
                'Continue?',
 'rep_status': 'Replaced: %s',
 'add_need_dir': 'Select the destination folder in the list (or a file inside it) and press Add again.',
 'add_ask': 'Destination inside the .sah:\n  %s\n\nYes = choose files\nNo = choose a folder\nCancel = exit',
 'add_files': 'Files to add to %s',
 'add_folder': 'Folder to add to %s',
 'add_conflict': '%d file(s) with the same name already exist:\n'
                 '\n'
                 '%s\n'
                 '\n'
                 'Yes = replace them\n'
                 'No = skip them (do not add those)\n'
                 'Cancel = cancel everything',
 'add_none': 'There are no files to add.',
 'del_sel': 'Select the files or folders to delete.',
 'del_root': 'The root folder cannot be deleted.',
 'del_confirm': 'You are about to DELETE from the index (.sah):\n'
                '\n'
                '%s\n'
                '\n'
                '(%d file(s) and %d folder(s) in total, including folder contents).\n'
                '\n'
                'The data stays in the .saf until Compact; Restore brings it back.\n'
                '\n'
                'Continue?',
 'cmp_save': 'Save the compacted .sah as (must be another file)',
 'cmp_same': 'Choose another name or folder: cannot compact onto the same file.',
 'rst_confirm': 'Bring %s and its .saf back to the original state (before the first change)?\n'
                '\n'
                'ALL changes made since then will be lost.',
 'e_notsah': "Not a Shaiya .sah (missing 'SAH' signature; it may be encrypted).",
 'e_trunc': 'The .sah is truncated or corrupt.',
 'e_nosaf': 'Cannot find the .saf next to %s',
 'e_range': 'Entry outside the .saf (wrong or truncated .saf): %s',
 'e_filetrunc': 'The .saf ended unexpectedly while reading %s',
 'e_nofolder': 'Folder does not exist: %s',
 'e_nobak': 'There is no backup (data.sah.bak) from a previous change.',
 'c_warn_hdr': 'Warning: the header says %d files but the index has %d.',
 'c_outside': 'Warning: %d files point outside the .saf (this .saf does not match this .sah or is '
              'incomplete).',
 'be_unpacked': 'Unpacked %d files into %s',
 'be_extracted': 'Extracted %d files into %s',
 'be_skipped': 'Skipped (outside the .saf): %d',
 'be_backup': 'Backup copy: %s',
 'be_modified': 'Added: %d new files, replaced: %d, deleted: %d files.',
 'be_created': 'Created %s + .saf: %d files, %d folders, %s',
 'be_compacted': 'Compacted into %s + .saf: %s (was %s).\nTo use it, rename it to data.sah / data.saf.',
 'be_restored': 'Restored to the original: %s',
 'be_crc': "'extra' field = CRC32 in %d of %d sample files.",
 'c_files_n': 'files',
 'c_list_sum': '\n%d files, %d folders, %s',
 'c_menu_title': '=== SAH Tool - Shaiya ===',
 'c_m1': '1) List the contents of a .sah',
 'c_m2': '2) Unpack a .sah/.saf into a folder',
 'c_m3': '3) Pack a folder into a .sah/.saf',
 'c_m4': '4) Compact (rewrite without leftovers)',
 'c_m5': '5) Restore to the original',
 'c_m6': '6) Idioma / Language / Idioma',
 'c_m0': '0) Exit',
 'c_opt': 'Option: ',
 'c_sah_path': '.sah path: ',
 'c_outdir': 'Output folder: ',
 'c_srcdir': 'Source folder: ',
 'c_sah_new': 'New .sah (e.g. new\\data.sah): ',
 'c_overwrite': 'Already exists, overwrite? (y/n): ',
 'c_sure': 'Sure? (y/n): ',
 'c_lang_ask': 'Language (es/pt/en): ',
 'c_notfound': 'Not found in the .sah: %s',
 'btn_mkpatch': 'Create patch',
 'btn_applypatch': 'Apply patch',
 'dlg_title': 'Create updater patch',
 'dlg_server': 'Web server folder (where UpdateVersion.ini and patch\\ go):',
 'dlg_number': 'Patch number:',
 'dlg_name': 'Will create:  %s',
 'dlg_sources': 'Patch contents (can be combined):',
 'dlg_src_changes': 'Changes made to the open data.sah since the .bak: %d file(s)',
 'dlg_src_nochanges': 'Changes made to the open data.sah (no .bak: not modified yet)',
 'dlg_src_data': 'Folder with files for data\\ (same layout: item\\, world\\, ...):',
 'dlg_src_loose': 'Loose files for the client folder (game.exe, .dll, ...):',
 'dlg_ini': 'Update UpdateVersion.ini (PatchFileVersion = patch number)',
 'dlg_create': 'Create',
 'dlg_cancel': 'Cancel',
 'dlg_need_server': 'Choose the web server folder.',
 'dlg_need_src': 'Choose at least one content: the changes, a folder for data\\ or loose files.',
 'dlg_exists': '%s already exists.\n\nOverwrite it?',
 'dlg_hint': 'The patch is a .zip (deflate) with update.sah + update.saf, the loose files and delete.lst '
             '(what gets deleted).\n'
             "The updater downloads it if the client's CurrentVersion (Version.ini) is lower than "
             'PatchFileVersion.',
 'ap_pick': 'Choose the patch (.patch) to apply',
 'ap_confirm': 'Apply %s to %s?\n'
               '\n'
               'Does the same as the updater: merges update.sah/.saf into data.sah/.saf (a .bak is kept for '
               'Restore), copies the loose files to the client folder and sets CurrentVersion in '
               'Version.ini.',
 'ft_patch': 'Shaiya patches',
 'p_empty': 'The patch would be empty.',
 'p_created': 'Patch created: %s\n  %d file(s) in update.sah/.saf, %d loose file(s), %s',
 'p_deleted_warn': 'Warning: %d file(s) deleted from the index are NOT in the patch (the updater only '
                   'adds/replaces):\n'
                   '  %s',
 'p_ini': '%s: PatchFileVersion=%d',
 'p_ini_client': '%s: CurrentVersion=%d',
 'p_applied': 'Patch %s applied (%d loose file(s) copied to the client).',
 'c_m7': '7) Create patch (psNNNN.patch)',
 'c_m8': '8) Apply patch to a client',
 'c_server': 'Web server folder: ',
 'c_num': 'Patch number [%d]: ',
 'c_datadir': 'Folder for data\\ (Enter = none): ',
 'c_changes': 'data.sah with changes (Enter = none): ',
 'c_loose': 'Loose files folder (Enter = none): ',
 'c_patchfile': '.patch file: ',
 'upd_title': 'Shaiya Updater',
 'upd_checking': 'Checking for updates at %s ...',
 'upd_conn_fail': 'Could not connect to the patch server:\n%s\n\n%s',
 'upd_versions': 'Installed version: %d   -   server version: %d',
 'upd_downloading': 'Downloading %s  (%d of %d)  %s / %s  ·  %s/s  ·  %s left',
 'upd_applying': 'Applying %s  (%d of %d)',
 'upd_uptodate': 'The game is up to date (version %d).',
 'upd_done': 'Updated to version %d.',
 'upd_play': 'Play',
 'upd_exit': 'Exit',
 'upd_retry': 'Retry',
 'upd_err': 'Update error:\n%s',
 'upd_nogame': '%s was not found in the game folder.',
 'upd_nodata': '%s was not found. Put the updater in the client folder (next to data.sah).',
 'upd_badini': 'The server answered, but UpdateVersion.ini has no PatchFileVersion.',
 'upd_cfg_hint': 'Check Url= in %s',
 'upd_launching': 'Starting %s ...',
 'upd_uac_cancel': 'Windows did not grant administrator rights (the UAC prompt was cancelled).',
 'upd_launch_fail': 'Windows could not start %s (code %d: %s). Details in updater.log',
 'upd_news': 'News',
 'upd_bar_file': 'File',
 'upd_bar_total': 'Total',
 'ap_backup_ask': 'Save a copy of the files this patch is going to replace?\n'
                  '\n'
                  'They will be saved in:\n'
                  '%s\n'
                  '\n'
                  'With that folder you can later create a patch that reverts the change (Create patch > '
                  'From backup): it restores the original files and deletes the ones the patch added.',
 'p_backup_done': 'Backup: %d file(s) that will be replaced, in %s',
 'p_backup_new': "Note: %d file(s) in the patch are new. Those in data.sah go to the backup's delete.lst: "
                 'the revert patch deletes them. New loose files (game.exe, dll...) cannot be deleted by a '
                 'patch:\n'
                 '  %s',
 'bk_readme': 'Backup taken before applying %s to %s.\n'
              'To revert: SAH Tool > Create patch > From backup > choose this folder.\n'
              'data\\ = files from data.sah    sueltos\\ = files from the client folder    delete.lst = new '
              'files to delete',
 'bk_replaced': 'Replaced (they are in this backup, %d):',
 'bk_new': 'New (did not exist; those in data.sah are in delete.lst and the revert patch deletes them, %d):',
 'dlg_from_backup': 'From backup (revert)...',
 'dlg_backup_pick': 'Backup folder (backup_parches\\psNNNN)',
 'dlg_backup_bad': 'That folder has neither data\\ nor sueltos\\ (it is not a patch backup).',
 'c_backup': 'Save a copy of what gets replaced? (y/n): ',
 'fmt_ok': '.sah format: standard (OK).',
 'fmt_root': "Format: the root folder is named '%s' (it should have no name). shStudio, SAH-Editor and the "
             'SData converters cannot find the files.',
 'fmt_version': "Format: %d file(s) have a non-zero 'version' field (the original uses 0).",
 'fmt_fixed': 'Fixed: %s is now in standard format (the .saf was not touched).',
 'fmt_ask': 'This data.sah is not in the standard format:\n'
            '\n'
            '%s\n'
            '\n'
            'Fix it now? Only the .sah is rewritten (a few MB); the .saf is not touched and a copy is kept '
            'in data.sah.fmtbak.',
 'btn_fixformat': 'Fix format',
 'p_zipping': 'Compressing %s',
 'upd_compacting': 'Compacting data.saf (frees %s)...',
 'upd_compacting_p': 'Compacting data.saf (frees %s)...  %d%%',
 'upd_freed': '%s freed.',
 'cmp_nothing': 'No need to compact (%s unused).',
 'cmp_nospace': 'Not compacted: %s of free disk space is needed and there is %s.',
 'cmp_label': 'Compacting %s',
 'be_compacted_inplace': 'Compacted in place: %s freed (data.saf is now %s). Restore is no longer available '
                         '(data.sah.bak was deleted).',
 'cmp_where': 'Compact in place?\n'
              '\n'
              'Yes = rewrites data.sah/data.saf right here (%s unused). It needs free space for a new .saf '
              'and Restore will no longer be possible.\n'
              'No = save the compacted version to another file.',
 'pl_title': 'Player',
 'pl_volume': 'Volume:',
 'pl_loop': 'Loop',
 'pl_autoplay': 'Play on select',
 'pl_unavailable': 'Sound playback is available on Windows.',
 'pl_error': 'Could not play: %s',
 'btn_sdata': 'Edit SData',
 'sd_title': 'SData editor',
 'sd_pick': 'Select a .SData file in the list (for example Item\\Item.SData).',
 'sd_encoding': 'Text:',
 'sd_encrypted': 'encrypted (SEED)',
 'sd_plain': 'not encrypted',
 'sd_save_sah': 'Save into data.sah',
 'sd_save_file': 'Save as file...',
 'sd_export_csv': 'Export CSV',
 'sd_import_csv': 'Import CSV',
 'sd_dup': 'Duplicate row',
 'sd_del': 'Delete row(s)',
 'sd_export_plain': 'Export decrypted...',
 'sd_import_plain': 'Replace with file...',
 'sd_status': '%d of %d rows shown  -  %d unsaved change(s)  -  double-click a cell to edit it',
 'sd_fixed_rows': 'This table has a fixed number of rows (they cannot be added or deleted).',
 'sd_del_confirm': 'Delete %d row(s)?',
 'sd_csv_out': '%d rows exported to:\n%s',
 'sd_csv_in': 'Imported: %d value(s) changed. Review and save.',
 'sd_csv_cols': 'The CSV is missing columns: %s',
 'sd_csv_rows': 'The table has %d fixed rows and the CSV has %d.',
 'sd_enc_lose': 'Changing the encoding reloads the file and unsaved changes are lost. Continue?',
 'sd_close_unsaved': 'There are unsaved changes. Close anyway?',
 'sd_saved_to': 'Saved to:\n%s',
 'sd_unsupported': 'There is no table for %s yet.\n'
                   'You can export it decrypted to use it in another tool, and then put it back (it is '
                   'encrypted like the original).',
 'sd_enc_state': 'Encrypted: %s   -   decrypted size: %d bytes',
 'yes': 'yes',
 'no': 'no',
 'sq_title': 'Generate SQL',
 'sq_rows': 'Rows:',
 'sq_changed': 'changed (%d)',
 'sq_selected': 'selected (%d)',
 'sq_all': 'all (%d)',
 'sq_mode': 'Mode:',
 'sq_upsert': 'Update or add (deletes nothing)',
 'sq_replace': 'Replace the whole table',
 'sq_save': 'Save .sql...',
 'sq_copy': 'Copy',
 'sq_copied': 'Copied to the clipboard. Paste it into SQL Server Management Studio and run it (F5).',
 'sq_exec': 'Run on the server...',
 'sq_trunc': 'preview cut; the file and the copy are complete',
 'sq_count': '%d row(s) - %d KB',
 'sq_hint': 'For PS_GameDefs: Item.SData -> Items, Skill.SData/NpcSkill.SData -> Skills, Cash.SData -> '
            'ProductList. Client and database changes must match. Restart the game server after applying it.',
 'sq_warn_replace': 'WARNING: deletes the table and reloads it from the SData. Back up the database first '
                    '(Backup in SSMS).',
 'sq_no_pyodbc': 'Running it directly needs the pyodbc package (pip install pyodbc; the .exe includes it). '
                 'Meanwhile: Save .sql or Copy, and run it in SQL Server Management Studio.',
 'sq_server': 'Server (IP\\instance):',
 'sq_user': 'User:',
 'sq_pass': 'Password:',
 'sq_trusted': 'Windows authentication',
 'sq_exec_hint': 'The password is not saved. The SQL Server in the virtual machine must accept TCP '
                 'connections (SQL Server Configuration Manager > TCP/IP enabled, port 1433 open in the '
                 'firewall).',
 'sq_exec_confirm': 'Run the script on %s (PS_GameDefs database)?',
 'sq_exec_ok': 'Done: %d batch(es) executed.',
 'sq_exec_err': 'Error: %s',
 'btn_convert': 'Convert SData',
 'cv_title': 'Convert SData',
 'cv_add_disk': 'Add from disk...',
 'cv_add_sah': 'Add all SData from data.sah',
 'cv_clear': 'Clear',
 'cv_action': 'What to do (with the ones selected in the list, or all of them if none is selected)',
 'cv_decrypt': 'Decrypt',
 'cv_encrypt': 'Encrypt',
 'cv_to_csv': 'SData → CSV',
 'cv_from_csv': 'CSV → SData',
 'cv_to_sql': 'SData → SQL',
 'cv_out': 'Output folder (and CSV folder):',
 'cv_put_sah': 'Put the resulting SData into data.sah',
 'cv_hint': 'CSV → SData: uses the original SData from the list and looks in the output folder for the CSV '
            'with the same name made by SData → CSV (Item.csv, Skill.csv...). You can edit the CSV in Excel; '
            'added or removed rows are applied.',
 'cv_run': 'Convert',
 'cv_need': 'Add files and choose the output folder.',
 'cv_no_table': 'this file has no table (use Decrypt/Encrypt)',
 'cv_put_done': 'Putting %d file(s) into data.sah...',
 'cv_done': 'Finished.',
 'cv_plain_note': 'in the original client this file is NOT encrypted; use the decrypted one if you put it '
                  'into data.sah',
 'dlg_src_delete': 'Files to delete from data.sah (delete.lst, one path per line: Item\\old.dds):',
 'p_dels': 'delete.lst: the patch deletes %d file(s) from data.sah:\n  %s',
 'bk_deleted': 'deleted by the patch',
 'pf_badcomp': '%s uses a compression that cannot be read (type %d). Re-zip the patch as a normal .zip '
               '(deflate).',
 'pf_backslash': 'zip paths with backslashes (\\)',
 'pf_names': 'different names: %s %s (standard is update.sah / update.saf / delete.lst)',
 'pf_nopair': 'The patch has a .sah or .saf without its pair: it is incomplete.',
 'pf_prefix': 'everything is inside the "%s" folder of the zip',
 'pf_root': 'update.sah root folder has a name ("%s")',
 'pf_version': 'update.sah has a non-zero version field in %d file(s)',
 'pf_datadir': 'update.sah has everything inside a "data" folder (removed)',
 'pf_dupes': 'update.sah has %d duplicated folder(s)/file(s) (merged)',
 'pf_outside': 'Damaged patch: %s (and %d in total) points outside the .saf. Nothing was applied.',
 'pf_crc': 'Damaged patch: %s fails the zip check (incomplete download?).',
 'pf_badzip': '%s is not a valid patch (zip): %s',
 'pf_ok': '%s is already in standard format.',
 'pf_fixed': 'Patch repaired: %s (the original was kept as .orig)\nFixed:\n%s',
 'pf_issues': 'Differences from the standard format (fixed when applying; fixpatch makes it standard):',
 'pv_info': '%s opened (read only): %d loose file(s), %d to delete.',
 'pv_loose': 'Loose files (copied to the client folder):',
 'pv_title': '(patch, read only)',
 'pv_readonly': 'This is a patch opened for viewing. To change it, extract what you need and create a new '
                'patch.',
 'pv_fix_ask': '%s is not in standard format:\n'
               '%s\n'
               '\n'
               'SAH Tool and Shaiya Updater apply it anyway, but other updaters may fail. Repair it now? '
               '(the original is kept as .orig)',
 'e_nofile': 'File not found: %s',
 'p_upd_notexe': '%s is not an .exe.',
 'p_upd_published': 'New updater published: %s\n'
                    '%s: UpdaterVersion=%d (players get it when they open the updater)',
 'dlg_src_updater': 'New ShaiyaUpdater.exe (optional: published in updater\\ and players update themselves):',
 'upd_self_dl': 'Downloading the new updater (version %d)...',
 'upd_self_restart': 'Updater updated: restarting...',
 'upd_self_bad': 'The new updater on the server is not a valid .exe.',
 'btn_3d': '3D view',
 'm3d_title': '3D viewer',
 'm3d_pause': 'Pause',
 'm3d_play': 'Play',
 'm3d_spin': 'Auto-rotate',
 'm3d_effects': 'Effects',
 'm3d_reset': 'Reset view',
 'm3d_png': 'Save PNG',
 'm3d_hint': 'Drag: rotate · Wheel: zoom · Double click: reset view',
 'm3d_rest': '(rest pose)',
 'm3d_none': 'This file has no models that can be shown.',
 'm3d_norow': 'This row has no model (empty, or the mesh is not in data.sah).',
 'm3d_cant': 'Could not show it in 3D.',
 'm3d_pick': 'Pick a .MON, .3DC, .3DO, .ITM, .MLT, .SMOD, .VANI, .3DE or .EFT file in the list.',
 'm3d_numpy': 'The 3D viewer needs numpy (pip install numpy). The .exe from build_exe.bat already includes '
              'it.',
 'm3d_dbl_hint': '3D model\n\nDouble click or "3D view" to see it rotating.',
 'sd_tab_all': 'All',
 'cp_edit': 'Edit product...',
 'cp_title': 'Product',
 'cp_name': 'Name:',
 'cp_code': 'Code:',
 'cp_desc': 'Description:',
 'cp_bag': 'Bag:',
 'cp_cost': 'Cost:',
 'cp_icon': 'Icon:',
 'cp_items': 'Bundle items (ItemID · count)',
 'cp_browse': 'Browse items...',
 'cp_use': 'Use in slot',
 'cp_noitems': 'Item\\Item.SData was not found in the open data.sah.',
 'sd_3d_nosah': 'Open the SData from data.sah (double click in the list) to see the models.',
 'sd_3d_none': 'This row has no 3D model (or its model table is not in data.sah).',
 'sd_sel_info': 'SData file: %s\n\nDouble click or "Edit SData" to open it.',
 'mq_title': 'Merchant',
 'mq_edit': 'Edit merchant...',
 'mq_type': 'Type:',
 'mq_sell': 'Sell to:',
 'mq_welcome': 'Welcome message:',
 'mq_sold': 'Sold items:',
 'mq_avail': 'Available items (double click or << to add)',
 'mq_remove': 'Remove',
 'mq_pick': 'Pick a merchant in the Merchants tab.',
 'upd_self_dl_p': 'Downloading the new updater (version %d)  %s / %s  ·  %s/s  ·  %s left'}
