# 平台收據輸出恢復

首次獨立十二物件 C／C++ 編譯及完整查核的 Shell exit=0，但 stdout JSON 超過工具輸出限額（43,278 tokens），工具顯示 truncated。該預覽沒有被解析或保存為有效證據。

編譯產生的 ELF／stack sidecar 仍在原路徑。audit_platform.py 新增明確 --reuse C_BUILD CPP_BUILD 模式，只重新讀取、雜湊及解析這些現有物件並重做全部驗證，不重編譯、不重新連結，也不執行 target。正式 platform-evidence.json 明示 compiled_this_run=false、reused_previously_compiled_objects=true。收據只列 sidecar 路徑與 SHA，原始完整文字保留在其檔案。

這不是重新執行相同 producer 以索取相同過大輸出；最終檢查針對保存的原物件，向量表、relocation、函式及 alias 仍完整解析。來源和 compiler／linker 的 SHA 與編譯 flags／recipe 均保留；本次再次解析與原編譯的證據界線明確分開。
