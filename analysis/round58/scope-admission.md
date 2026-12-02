# R58 necessary code admission

Local public WCH MCU.c identifies a RAM-table LLE pointer cache before library initialization. A specifically admitted original14B prefix then confirms RAM20000008 to GP+384 at19740, between no external calls. This changes the next necessary implementation: reconstruct original HAL initializer19736..1986A308B and its directly required40021014 masked-update helper18E5A..18E7830B.

19736 is no longer treated as an entirely opaque code body. This scope is limited to its instructions and address references, preserves every original check/failure loop/call, and does not read or implement identity reader18CAA, UID values, ROM contents, version-string contents1A7A0, or the callback bodies194EE/19512/19544. Original helper1950C is already reconstructed and will use its existing hidden alias without duplication. Raw six-byte result copy is preserved without observing the values.

Earlier BLE11844 candidate reading was code-only[11844,12388)2884B, with64B entry and64B exit previews inside that same window. It is not reconstructed this round; the new actual provider writer takes priority. Initial19736 prefix capture admitted up to32B and returned30B of whole instructions, subsequently contained within the308B body. All admitted original reads are code-only, with canonical and fixed Runtime identity checked.

No target execution, emulation, hardware, network/API, allocation/address binding or check bypass is introduced. Prior protected bodies other than this justified19736 code admission remain excluded; original identity18CAA remains opaque. The existing R57 GP fixture stays a frozen R56-source subset; a new explicit R58 current-source binding will preserve its provenance while guarding the updated native profile.
