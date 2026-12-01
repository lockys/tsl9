	.text
	.option norelax
	.globl span_14056
span_14056:
	.option rvc
a_14056: c.addi16sp	sp, -0xc0
a_14058: c.swsp	s0, 0xb8(sp)
a_1405a: c.swsp	s1, 0xb4(sp)
a_1405c: c.swsp	s2, 0xb0(sp)
a_1405e: c.swsp	ra, 0xbc(sp)
a_14060: c.swsp	s3, 0xac(sp)
	.option norvc
a_14062: addi	a5, zero, 0x55
	.option rvc
a_14066: c.mv	s1, a0
a_14068: c.mv	s0, a2
a_1406a: c.mv	s2, a3
	.option norvc
a_1406c: beq	a1, a5, a_1408e
a_14070: bltu	a5, a1, a_140a6
a_14074: addi	a5, zero, 0x45
a_14078: beq	a1, a5, a_1408e
a_1407c: bltu	a1, a5, a_140ba
a_14080: addi	a5, a1, -0x52
a_14084: andi	a5, a5, 0xff
	.option rvc
a_14088: c.li	a4, 0x1
	.option norvc
a_1408a: bltu	a4, a5, a_140ba
	.option rvc
a_1408e: c.mv	a3, s2
a_14090: c.mv	a2, s0
a_14092: c.mv	a0, s1
a_14094: .4byte 0xbb7f50ef	/* jal	ra, 0x9c4a */
a_14098: c.lwsp	ra, 0xbc(sp)
a_1409a: c.lwsp	s0, 0xb8(sp)
a_1409c: c.lwsp	s1, 0xb4(sp)
a_1409e: c.lwsp	s2, 0xb0(sp)
a_140a0: c.lwsp	s3, 0xac(sp)
a_140a2: c.addi16sp	sp, 0xc0
a_140a4: c.jr	ra
	.option norvc
a_140a6: addi	a5, zero, 0xa8
a_140aa: beq	a1, a5, a_14122
a_140ae: bltu	a5, a1, a_140dc
a_140b2: addi	a5, zero, 0x57
a_140b6: beq	a1, a5, a_1408e
a_140ba: auipc	a5, 0x1fff8
a_140be: addi	a5, a5, 0x6da
a_140c2: auipc	a3, 0x1fff8
a_140c6: lhu	a3, 0x6d4(a3)
	.option rvc
a_140ca: c.mv	a4, a5
	.option norvc
a_140cc: beq	s1, a3, a_141ac
a_140d0: lhu	a5, 0x6(a5)
a_140d4: bne	s1, a5, a_14c7e
	.option rvc
a_140d8: c.li	a5, 0x1
a_140da: c.j	a_141ae
	.option norvc
a_140dc: addi	a5, zero, 0xad
a_140e0: beq	a1, a5, a_1417a
a_140e4: addi	a5, zero, 0xae
a_140e8: bne	a1, a5, a_140ba
a_140ec: andi	a1, a3, 0xff
	.option rvc
a_140f0: c.mv	a0, a2
a_140f2: .4byte 0xa00f50ef	/* jal	ra, 0x92f2 */
a_140f6: c.bnez	a0, a_14098
	.option norvc
a_140f8: auipc	a0, 0x0
a_140fc: addi	a0, a0, -0x170
a_14100: .4byte 0xfb1f40ef	/* jal	ra, 0x90b0 */
a_14104: .4byte 0x8a6f40ef	/* jal	ra, 0x81aa */
	.option rvc
a_14108: c.beqz	a0, a_14114
a_1410a: c.li	a0, 0x0
a_1410c: .4byte 0xde5f50ef	/* jal	ra, 0x9ef0 */
a_14110: .4byte 0x8fcfa0ef	/* jal	ra, 0xe20c */
a_14114: c.li	a2, 0x1
	.option norvc
a_14116: addi	a1, zero, 0xae
	.option rvc
a_1411a: c.mv	a0, s1
a_1411c: .4byte 0xe4bff0ef	/* jal	ra, 0x13f66 */
a_14120: c.j	a_14098
a_14122: c.li	a5, 0x4
	.option norvc
a_14124: bne	a3, a5, a_14098
a_14128: lui	a5, 0x62426
a_1412c: addi	a5, a5, 0x141
	.option rvc
a_14130: c.swsp	a5, 0x30(sp)
	.option norvc
a_14132: addi	a5, gp, 0x54
	.option rvc
a_14136: c.lw	a2, 0x0(a5)
a_14138: c.li	a3, 0x4
a_1413a: c.li	a5, 0x0
	.option norvc
a_1413c: add	a4, s0, a5
a_14140: add	a1, a2, a5
a_14144: lbu	a4, 0x0(a4)
a_14148: lbu	a1, 0xc(a1)
a_1414c: beq	a1, a4, a_14164
	.option rvc
a_14150: c.addi4spn	a1, sp, 0x30
a_14152: c.add	a1, a5
	.option norvc
a_14154: lbu	a1, 0x0(a1)
a_14158: beq	a1, a4, a_14164
	.option rvc
a_1415c: c.li	a2, 0x0
	.option norvc
a_1415e: addi	a1, zero, 0xa8
	.option rvc
a_14162: c.j	a_1411a
a_14164: c.addi	a5, 0x1
	.option norvc
a_14166: bne	a5, a3, a_1413c
	.option rvc
a_1416a: c.li	a1, 0x1
a_1416c: c.mv	a0, s1
a_1416e: .4byte 0xca1ff0ef	/* jal	ra, 0x13e0e */
a_14172: c.li	a0, 0x0
a_14174: .4byte 0xc61ff0ef	/* jal	ra, 0x13dd4 */
a_14178: c.j	a_14098
	.option norvc
a_1417a: andi	a1, a3, 0xff
	.option rvc
a_1417e: c.mv	a0, a2
a_14180: .4byte 0x972f50ef	/* jal	ra, 0x92f2 */
	.option norvc
a_14184: bne	a0, zero, a_14098
a_14188: auipc	a0, 0x0
a_1418c: addi	a0, a0, -0x200
a_14190: .4byte 0xf21f40ef	/* jal	ra, 0x90b0 */
a_14194: .4byte 0x816f40ef	/* jal	ra, 0x81aa */
	.option rvc
a_14198: c.beqz	a0, a_141a0
a_1419a: c.li	a0, 0x0
a_1419c: .4byte 0xd55f50ef	/* jal	ra, 0x9ef0 */
	.option norvc
a_141a0: addi	a1, zero, 0xad
	.option rvc
a_141a4: c.mv	a0, s1
a_141a6: .4byte 0xe67ff0ef	/* jal	ra, 0x1400c */
a_141aa: c.j	a_14098
a_141ac: c.li	a5, 0x0
a_141ae: c.slli	a5, 0x2
a_141b0: c.add	a5, a4
	.option norvc
a_141b2: lbu	a5, 0x4(a5)
a_141b6: andi	a5, a5, 0xff
	.option rvc
a_141ba: c.bnez	a5, a_141d6
	.option norvc
a_141bc: addi	a2, zero, 0x12c
	.option rvc
a_141c0: c.li	a3, 0x0
a_141c2: c.li	a1, 0x0
	.option norvc
a_141c4: auipc	a0, 0x0
a_141c8: addi	a0, a0, -0x3f0
a_141cc: .4byte 0xf59f40ef	/* jal	ra, 0x9124 */
a_141d0: addi	a2, zero, 0xff
	.option rvc
a_141d4: c.j	a_1415e
	.option norvc
a_141d6: addi	a5, zero, 0xb0
a_141da: beq	a1, a5, a_1423e
a_141de: bltu	a5, a1, a_1425e
a_141e2: addi	a5, zero, 0xa7
a_141e6: bltu	a5, a1, a_14230
a_141ea: addi	a5, zero, 0xa3
a_141ee: bgeu	a1, a5, a_1423e
a_141f2: addi	a5, zero, 0xa1
a_141f6: beq	a1, a5, a_1423e
a_141fa: addi	a5, zero, 0xab
a_141fe: beq	a1, a5, a_14ada
a_14202: bltu	a5, a1, a_143ca
a_14206: addi	a5, zero, 0xa4
a_1420a: beq	a1, a5, a_14a40
a_1420e: bltu	a5, a1, a_14382
a_14212: addi	a5, zero, 0xa1
a_14216: beq	a1, a5, a_149c2
a_1421a: bltu	a5, a1, a_14288
a_1421e: addi	a5, zero, 0xa0
a_14222: bne	a1, a5, a_14098
	.option rvc
a_14226: c.li	a1, 0x0
a_14228: c.mv	a0, s1
a_1422a: .4byte 0x97dff0ef	/* jal	ra, 0x13ba6 */
a_1422e: c.j	a_14172
	.option norvc
a_14230: addi	a5, a1, 0x56
a_14234: andi	a5, a5, 0xff
	.option rvc
a_14238: c.li	a4, 0x1
	.option norvc
a_1423a: bltu	a4, a5, a_141fa
	.option rvc
a_1423e: c.swsp	a1, 0xc(sp)
a_14240: .4byte 0xf6bf30ef	/* jal	ra, 0x81aa */
a_14244: c.lwsp	a1, 0xc(sp)
a_14246: c.bnez	a0, a_141fa
a_14248: c.li	a3, 0x0
	.option norvc
a_1424a: addi	a2, zero, 0x12c
	.option rvc
a_1424e: c.li	a1, 0x0
	.option norvc
a_14250: auipc	a0, 0x0
a_14254: addi	a0, a0, -0x2c8
a_14258: .4byte 0xecdf40ef	/* jal	ra, 0x9124 */
	.option rvc
a_1425c: c.j	a_14098
	.option norvc
a_1425e: addi	a5, zero, 0xc1
a_14262: bltu	a5, a1, a_1427a
a_14266: addi	a5, zero, 0xc0
a_1426a: bgeu	a1, a5, a_1423e
a_1426e: addi	a5, a1, 0x47
a_14272: andi	a5, a5, 0xff
	.option rvc
a_14276: c.li	a4, 0x2
a_14278: c.j	a_1423a
	.option norvc
a_1427a: addi	a5, zero, 0xd0
a_1427e: beq	a1, a5, a_1423e
a_14282: addi	a5, zero, 0xf0
	.option rvc
a_14286: c.j	a_141f6
	.option norvc
a_14288: addi	a5, zero, 0xa2
a_1428c: beq	a1, a5, a_149fc
a_14290: addi	a5, zero, 0xa3
a_14294: bne	a1, a5, a_14098
a_14298: addi	a5, zero, 0x4c
a_1429c: bne	s2, a5, a_14a24
a_142a0: lui	a5, 0x40
	.option rvc
a_142a4: c.lw	a5, 0x70(a5)
	.option norvc
a_142a6: addi	a0, zero, 0x4c
	.option rvc
a_142aa: c.jalr	a5
a_142ac: c.mv	s2, a0
	.option norvc
a_142ae: beq	a0, zero, a_14a24
a_142b2: lui	a5, 0x40
	.option rvc
a_142b6: c.lw	a5, 0x4c(a5)
	.option norvc
a_142b8: addi	a2, zero, 0x4c
	.option rvc
a_142bc: c.mv	a1, s0
a_142be: c.jalr	a5
a_142c0: c.li	a1, 0xe
	.option norvc
a_142c2: addi	a0, s2, 0x4
a_142c6: .4byte 0x82cf50ef	/* jal	ra, 0x92f2 */
a_142ca: sltiu	s3, a0, 0x1
a_142ce: addi	a4, s2, 0x24
a_142d2: addi	a3, s2, 0x28
a_142d6: addi	a2, zero, 0x5e
a_142da: lbu	a5, 0x0(a4)
	.option rvc
a_142de: c.addi	a5, -0x20
	.option norvc
a_142e0: andi	a5, a5, 0xff
a_142e4: bltu	a2, a5, a_14a1e
	.option rvc
a_142e8: c.addi	a4, 0x1
	.option norvc
a_142ea: bne	a3, a4, a_142da
a_142ee: lui	a5, 0x40
	.option rvc
a_142f2: c.lw	a5, 0x68(a5)
a_142f4: c.mv	a0, s2
a_142f6: c.jalr	a5
	.option norvc
a_142f8: beq	s3, zero, a_14a24
a_142fc: addi	s1, gp, 0x54
	.option rvc
a_14300: c.lw	a5, 0x0(s1)
	.option norvc
a_14302: lbu	a4, 0x1b(s0)
a_14306: lbu	a5, 0x3(a5)
	.option rvc
a_1430a: c.xor	a5, a4
a_1430c: c.andi	a5, 0x10
a_1430e: c.beqz	a5, a_1431a
	.option norvc
a_14310: srli	a0, a4, 0x4
	.option rvc
a_14314: c.andi	a0, 0x1
a_14316: .4byte 0xfecf50ef	/* jal	ra, 0x9b02 */
a_1431a: c.lw	a5, 0x0(s1)
	.option norvc
a_1431c: lbu	a4, 0x18(s0)
a_14320: lbu	a5, 0x0(a5)
	.option rvc
a_14324: c.xor	a5, a4
a_14326: c.andi	a5, 0x7
a_14328: c.beqz	a5, a_1432e
a_1432a: .4byte 0xf12fb0ef	/* jal	ra, 0xfa3c */
	.option norvc
a_1432e: lui	s2, 0x40
a_14332: lw	a5, 0x4c(s2)
	.option rvc
a_14336: c.lw	a0, 0x0(s1)
a_14338: c.li	a2, 0x10
	.option norvc
a_1433a: addi	a1, s0, 0x18
	.option rvc
a_1433e: c.jalr	a5
a_14340: c.lw	a0, 0x0(s1)
	.option norvc
a_14342: lw	a5, 0x4c(s2)
	.option rvc
a_14346: c.li	a2, 0x10
	.option norvc
a_14348: addi	a1, s0, 0x3b
a_1434c: addi	a0, a0, 0x60
	.option rvc
a_14350: c.jalr	a5
a_14352: .4byte 0xde7fe0ef	/* jal	ra, 0x13138 */
a_14356: c.li	a3, 0x0
	.option norvc
a_14358: addi	a2, zero, 0x64
	.option rvc
a_1435c: c.li	a1, 0x0
	.option norvc
a_1435e: auipc	a0, 0xffff5
a_14362: addi	a0, a0, 0x2b0
a_14366: .4byte 0xdbff40ef	/* jal	ra, 0x9124 */
	.option rvc
a_1436a: c.li	a0, 0x0
a_1436c: .4byte 0xa69ff0ef	/* jal	ra, 0x13dd4 */
a_14370: c.lw	a5, 0x0(s1)
	.option norvc
a_14372: lbu	a5, 0x4(a5)
	.option rvc
a_14376: c.andi	a5, 0x8
	.option norvc
a_14378: beq	a5, zero, a_14098
a_1437c: .4byte 0xe91f90ef	/* jal	ra, 0xe20c */
	.option rvc
a_14380: c.j	a_14098
	.option norvc
a_14382: addi	a5, zero, 0xa6
a_14386: beq	a1, a5, a_149d4
a_1438a: bltu	a1, a5, a_14a56
a_1438e: addi	a5, zero, 0xa7
a_14392: beq	a1, a5, a_149ea
a_14396: addi	a5, zero, 0xa9
a_1439a: bne	a1, a5, a_14098
	.option rvc
a_1439e: c.li	a5, 0x19
	.option norvc
a_143a0: bgeu	a5, s2, a_14ad4
a_143a4: addi	a5, gp, 0x54
	.option rvc
a_143a8: c.lw	a5, 0x0(a5)
	.option norvc
a_143aa: addi	a4, s0, 0x12
a_143ae: addi	a1, s0, 0x16
	.option rvc
a_143b2: c.addi	a5, 0xc
a_143b4: c.mv	a0, a5
	.option norvc
a_143b6: lbu	a2, 0x0(a4)
a_143ba: lbu	a3, 0x0(a5)
a_143be: beq	a2, a3, a_14a96
	.option rvc
a_143c2: c.li	a2, 0x0
	.option norvc
a_143c4: addi	a1, zero, 0xa9
	.option rvc
a_143c8: c.j	a_1411a
	.option norvc
a_143ca: addi	a5, zero, 0xbb
a_143ce: beq	a1, a5, a_149b0
a_143d2: bltu	a5, a1, a_1447a
a_143d6: addi	a5, zero, 0xb0
a_143da: beq	a1, a5, a_144f8
a_143de: bltu	a5, a1, a_14446
a_143e2: addi	a5, zero, 0xaf
a_143e6: bne	a1, a5, a_14098
	.option rvc
a_143ea: c.li	a5, 0x2
	.option norvc
a_143ec: bne	s2, a5, a_14098
a_143f0: auipc	a0, 0x0
a_143f4: addi	a0, a0, -0x468
a_143f8: .4byte 0xcb9f40ef	/* jal	ra, 0x90b0 */
a_143fc: lbu	a5, 0x0(s0)
a_14400: lbu	s0, 0x1(s0)
	.option rvc
a_14404: c.slli	a5, 0x8
a_14406: c.or	s0, a5
a_14408: .4byte 0xf2df40ef	/* jal	ra, 0x9334 */
	.option norvc
a_1440c: sub	s2, a0, s0
a_14410: sltiu	s2, s2, 0x1
a_14414: bne	a0, s0, a_1443e
a_14418: .4byte 0xad9f50ef	/* jal	ra, 0x9ef0 */
a_1441c: addi	a5, gp, 0x54
	.option rvc
a_14420: c.lw	a5, 0x0(a5)
	.option norvc
a_14422: lbu	a4, 0x4(a5)
	.option rvc
a_14426: c.andi	a4, 0x8
a_14428: c.beqz	a4, a_14438
	.option norvc
a_1442a: lbu	a4, 0x4(a5)
	.option rvc
a_1442e: c.andi	a4, -0x9
	.option norvc
a_14430: sb	a4, 0x4(a5)
a_14434: .4byte 0xd05fe0ef	/* jal	ra, 0x13138 */
	.option rvc
a_14438: c.li	a0, 0x0
a_1443a: .4byte 0xdd3f30ef	/* jal	ra, 0x820c */
a_1443e: c.mv	a2, s2
	.option norvc
a_14440: addi	a1, zero, 0xaf
	.option rvc
a_14444: c.j	a_1411a
	.option norvc
a_14446: addi	a5, zero, 0xb9
a_1444a: beq	a1, a5, a_14b8c
a_1444e: addi	a5, zero, 0xba
a_14452: bne	a1, a5, a_14098
	.option rvc
a_14456: c.li	a5, 0x1
	.option norvc
a_14458: bne	s2, a5, a_14b50
a_1445c: lbu	a5, 0x0(s0)
a_14460: beq	a5, s2, a_14b3a
	.option rvc
a_14464: c.li	a4, 0x2
	.option norvc
a_14466: bne	a5, a4, a_14098
	.option rvc
a_1446a: c.li	a1, 0x0
a_1446c: c.li	a0, 0x1
a_1446e: .4byte 0x9e0fe0ef	/* jal	ra, 0x1264e */
a_14472: c.mv	a0, s1
a_14474: .4byte 0xa5cff0ef	/* jal	ra, 0x136d0 */
a_14478: c.j	a_14098
	.option norvc
a_1447a: addi	a5, zero, 0xc1
a_1447e: beq	a1, a5, a_1499a
a_14482: bltu	a5, a1, a_144c2
a_14486: addi	a5, zero, 0xc0
a_1448a: bne	a1, a5, a_14098
	.option rvc
a_1448e: c.li	a4, 0x1
	.option norvc
a_14490: lbu	a5, 0x0(s0)
a_14494: bne	s2, a4, a_147e4
a_14498: beq	a5, s2, a_147c6
a_1449c: beq	a5, zero, a_147ae
	.option rvc
a_144a0: c.li	a4, 0x2
	.option norvc
a_144a2: bne	a5, a4, a_14098
	.option rvc
a_144a6: c.li	a1, 0x2
a_144a8: c.mv	a0, s1
a_144aa: .4byte 0xefcff0ef	/* jal	ra, 0x13ba6 */
a_144ae: c.li	a0, 0x0
a_144b0: .4byte 0xdf0fe0ef	/* jal	ra, 0x12aa0 */
a_144b4: c.li	a0, 0x1
a_144b6: .4byte 0xdeafe0ef	/* jal	ra, 0x12aa0 */
a_144ba: c.li	a0, 0x2
a_144bc: .4byte 0xde4fe0ef	/* jal	ra, 0x12aa0 */
a_144c0: c.j	a_14098
	.option norvc
a_144c2: addi	a5, zero, 0xd0
a_144c6: beq	a1, a5, a_14512
a_144ca: addi	a5, zero, 0xf0
a_144ce: bne	a1, a5, a_14098
	.option rvc
a_144d2: c.li	a5, 0xd
	.option norvc
a_144d4: bgeu	a5, s2, a_14098
	.option rvc
a_144d8: c.li	a1, 0xe
a_144da: c.mv	a0, s0
a_144dc: .4byte 0xe17f40ef	/* jal	ra, 0x92f2 */
	.option norvc
a_144e0: bne	a0, zero, a_14098
a_144e4: addi	a2, s2, -0xe
	.option rvc
a_144e8: c.slli	a2, 0x10
a_144ea: c.srli	a2, 0x10
	.option norvc
a_144ec: addi	a1, s0, 0xe
	.option rvc
a_144f0: c.mv	a0, s1
a_144f2: .4byte 0x9aefe0ef	/* jal	ra, 0x126a0 */
a_144f6: c.j	a_14098
	.option norvc
a_144f8: lbu	a4, 0x0(s0)
	.option rvc
a_144fc: c.li	a5, 0x1
a_144fe: c.li	a1, 0x0
	.option norvc
a_14500: bne	a4, a5, a_14740
	.option rvc
a_14504: c.li	a1, 0x1
a_14506: c.mv	a0, s1
a_14508: .4byte 0xe9eff0ef	/* jal	ra, 0x13ba6 */
a_1450c: .4byte 0xf42ff0ef	/* jal	ra, 0x13c4e */
a_14510: c.j	a_14098
	.option norvc
a_14512: lbu	a5, 0x0(s0)
	.option rvc
a_14516: c.li	a4, 0x4
	.option norvc
a_14518: bltu	a4, a5, a_14098
a_1451c: auipc	a4, 0x6
a_14520: addi	a4, a4, 0x188
	.option rvc
a_14524: c.slli	a5, 0x2
a_14526: c.add	a5, a4
a_14528: c.lw	a5, 0x0(a5)
a_1452a: c.add	a5, a4
a_1452c: c.jr	a5
a_1452e: c.mv	a0, s1
a_14530: c.li	a1, 0x0
a_14532: .4byte 0xe74ff0ef	/* jal	ra, 0x13ba6 */
a_14536: c.li	a0, 0x0
a_14538: .4byte 0xd98fe0ef	/* jal	ra, 0x12ad0 */
a_1453c: c.j	a_14098
a_1453e: c.mv	a0, s1
a_14540: c.li	a1, 0x3
a_14542: .4byte 0xe64ff0ef	/* jal	ra, 0x13ba6 */
a_14546: c.li	a0, 0x2
a_14548: c.j	a_14538
a_1454a: c.li	a1, 0x3
a_1454c: c.mv	a0, s1
a_1454e: .4byte 0xe58ff0ef	/* jal	ra, 0x13ba6 */
	.option norvc
a_14552: auipc	a5, 0x1fff8
a_14556: lbu	a5, 0x242(a5)
a_1455a: bne	a5, zero, a_14098
a_1455e: lui	a5, 0x40
	.option rvc
a_14562: c.lw	a5, 0x48(a5)
a_14564: c.li	a2, 0x1d
a_14566: c.li	a1, 0x0
a_14568: c.addi4spn	a0, sp, 0x30
a_1456a: c.jalr	a5
a_1456c: c.addi4spn	a2, sp, 0x24
a_1456e: c.li	a1, 0x1
a_14570: c.li	a0, 0x1
a_14572: .4byte 0xd37f30ef	/* jal	ra, 0x82a8 */
	.option norvc
a_14576: lbu	a5, 0x28(sp)
a_1457a: lbu	a4, 0x27(sp)
	.option rvc
a_1457e: c.addi4spn	a2, sp, 0x24
a_14580: c.slli	a5, 0x8
a_14582: c.or	a5, a4
	.option norvc
a_14584: sh	a5, 0x30(sp)
a_14588: lbu	a5, 0x2a(sp)
a_1458c: lbu	a4, 0x29(sp)
	.option rvc
a_14590: c.li	a1, 0xb
a_14592: c.slli	a5, 0x8
a_14594: c.or	a5, a4
a_14596: c.li	a0, 0x1
	.option norvc
a_14598: sh	a5, 0x32(sp)
a_1459c: .4byte 0xd0df30ef	/* jal	ra, 0x82a8 */
a_145a0: lbu	a5, 0x28(sp)
a_145a4: lbu	a4, 0x29(sp)
	.option rvc
a_145a8: c.addi4spn	a2, sp, 0x24
a_145aa: c.slli	a5, 0x8
a_145ac: c.slli	a4, 0x10
a_145ae: c.add	a5, a4
	.option norvc
a_145b0: lbu	a4, 0x27(sp)
	.option rvc
a_145b4: c.li	a1, 0x5
a_145b6: c.li	a0, 0x1
a_145b8: c.add	a5, a4
	.option norvc
a_145ba: lbu	a4, 0x2a(sp)
	.option rvc
a_145be: c.slli	a4, 0x18
a_145c0: c.add	a5, a4
a_145c2: c.swsp	a5, 0x34(sp)
	.option norvc
a_145c4: lbu	a4, 0x2d(sp)
a_145c8: lbu	a5, 0x2c(sp)
	.option rvc
a_145cc: c.slli	a4, 0x10
a_145ce: c.slli	a5, 0x8
a_145d0: c.add	a5, a4
	.option norvc
a_145d2: lbu	a4, 0x2b(sp)
	.option rvc
a_145d6: c.add	a5, a4
	.option norvc
a_145d8: lbu	a4, 0x2e(sp)
	.option rvc
a_145dc: c.slli	a4, 0x18
a_145de: c.add	a5, a4
a_145e0: c.swsp	a5, 0x38(sp)
a_145e2: .4byte 0xcc7f30ef	/* jal	ra, 0x82a8 */
a_145e6: c.lwsp	a4, 0x28(sp)
a_145e8: c.lwsp	a3, 0x24(sp)
a_145ea: c.lui	a5, 0x1
	.option norvc
a_145ec: addi	a1, a5, -0x1
a_145f0: srli	a2, a3, 0x1a
a_145f4: andi	a3, a4, 0x3f
	.option rvc
a_145f8: c.slli	a3, 0x6
a_145fa: c.or	a3, a2
a_145fc: c.and	a3, a1
	.option norvc
a_145fe: slli	a2, a3, 0x10
	.option rvc
a_14602: c.lwsp	a3, 0x40(sp)
	.option norvc
a_14604: lui	a5, 0xf0010
	.option rvc
a_14608: c.addi	a5, -0x1
a_1460a: c.and	a3, a5
	.option norvc
a_1460c: srli	a5, a4, 0x8
	.option rvc
a_14610: c.and	a5, a1
a_14612: c.or	a3, a2
a_14614: c.slli	a5, 0x10
	.option norvc
a_14616: slli	a4, a3, 0x4
	.option rvc
a_1461a: c.srli	a5, 0x10
	.option norvc
a_1461c: slli	a2, a5, 0x1c
	.option rvc
a_14620: c.srli	a4, 0x4
a_14622: c.or	a4, a2
a_14624: c.srli	a5, 0x4
a_14626: c.addi4spn	a2, sp, 0x24
a_14628: c.li	a1, 0x6
a_1462a: c.li	a0, 0x1
a_1462c: c.swsp	a4, 0x40(sp)
	.option norvc
a_1462e: sb	a5, 0x44(sp)
a_14632: .4byte 0xc77f30ef	/* jal	ra, 0x82a8 */
a_14636: lbu	a5, 0x2a(sp)
a_1463a: lbu	a4, 0x29(sp)
	.option rvc
a_1463e: c.addi4spn	a2, sp, 0x24
a_14640: c.slli	a5, 0x8
a_14642: c.or	a5, a4
	.option norvc
a_14644: sh	a5, 0x3e(sp)
a_14648: lbu	a5, 0x2c(sp)
a_1464c: lbu	a4, 0x2b(sp)
	.option rvc
a_14650: c.li	a1, 0x7
a_14652: c.slli	a5, 0x8
a_14654: c.or	a5, a4
a_14656: c.li	a0, 0x1
	.option norvc
a_14658: sh	a5, 0x3c(sp)
a_1465c: .4byte 0xc4df30ef	/* jal	ra, 0x82a8 */
a_14660: lbu	a5, 0x2a(sp)
a_14664: lbu	a4, 0x29(sp)
	.option rvc
a_14668: c.addi4spn	a2, sp, 0x24
a_1466a: c.slli	a5, 0x8
a_1466c: c.or	a5, a4
a_1466e: c.li	a1, 0x3
a_14670: c.li	a0, 0x1
	.option norvc
a_14672: sh	a5, 0x40(sp)
a_14676: .4byte 0xc33f30ef	/* jal	ra, 0x82a8 */
a_1467a: lbu	a3, 0x26(sp)
	.option rvc
a_1467e: c.li	a4, 0x8
a_14680: c.li	a5, 0x1
	.option norvc
a_14682: bne	a3, a4, a_14696
a_14686: lbu	a5, 0x2d(sp)
a_1468a: lbu	a4, 0x2c(sp)
	.option rvc
a_1468e: c.slli	a5, 0x8
a_14690: c.or	a5, a4
	.option norvc
a_14692: andi	a5, a5, 0x3ff
	.option rvc
a_14696: c.lwsp	a4, 0x44(sp)
	.option norvc
a_14698: lui	a3, 0xfffc0
a_1469c: addi	a3, a3, 0xff
	.option rvc
a_146a0: c.and	a4, a3
a_146a2: c.slli	a5, 0x8
a_146a4: c.or	a5, a4
a_146a6: c.swsp	a5, 0x44(sp)
a_146a8: .4byte 0xe43f80ef	/* jal	ra, 0xd4ea */
	.option norvc
a_146ac: andi	a0, a0, 0x3ff
a_146b0: slli	a5, a0, 0x12
	.option rvc
a_146b4: c.lwsp	a0, 0x44(sp)
	.option norvc
a_146b6: lui	a4, 0xf0040
	.option rvc
a_146ba: c.addi	a4, -0x1
a_146bc: c.and	a0, a4
a_146be: c.or	a0, a5
a_146c0: c.swsp	a0, 0x44(sp)
a_146c2: .4byte 0xdb1f80ef	/* jal	ra, 0xd472 */
a_146c6: c.lwsp	a5, 0x44(sp)
	.option norvc
a_146c8: slli	a4, a0, 0x1e
	.option rvc
a_146cc: c.srli	a0, 0x2
a_146ce: c.slli	a5, 0x2
a_146d0: c.srli	a5, 0x2
a_146d2: c.or	a5, a4
a_146d4: c.swsp	a5, 0x44(sp)
a_146d6: c.lwsp	a5, 0x48(sp)
	.option norvc
a_146d8: andi	a0, a0, 0x7f
a_146dc: andi	a5, a5, -0x80
	.option rvc
a_146e0: c.or	a0, a5
a_146e2: c.swsp	a0, 0x48(sp)
a_146e4: .4byte 0xc3ff80ef	/* jal	ra, 0xd322 */
a_146e8: c.andi	a0, 0x3
	.option norvc
a_146ea: slli	a5, a0, 0x1c
	.option rvc
a_146ee: c.lwsp	a0, 0x44(sp)
	.option norvc
a_146f0: lui	a4, 0xd0000
	.option rvc
a_146f4: c.addi	a4, -0x1
a_146f6: c.and	a0, a4
a_146f8: c.or	a0, a5
a_146fa: c.swsp	a0, 0x44(sp)
a_146fc: .4byte 0xde5f80ef	/* jal	ra, 0xd4e0 */
	.option norvc
a_14700: andi	a0, a0, 0x7f
a_14704: slli	a5, a0, 0x7
	.option rvc
a_14708: c.lwsp	a0, 0x48(sp)
a_1470a: c.lui	a4, 0xffffc
	.option norvc
a_1470c: addi	a4, a4, 0x7f
	.option rvc
a_14710: c.and	a0, a4
a_14712: c.or	a0, a5
a_14714: c.swsp	a0, 0x48(sp)
a_14716: .4byte 0x975fb0ef	/* jal	ra, 0x1008a */
a_1471a: c.lwsp	a5, 0x48(sp)
	.option norvc
a_1471c: slli	a4, a0, 0xe
	.option rvc
a_14720: c.srli	a0, 0x12
a_14722: c.slli	a5, 0x12
a_14724: c.srli	a5, 0x12
a_14726: c.or	a5, a4
a_14728: c.swsp	a5, 0x48(sp)
	.option norvc
a_1472a: sb	a0, 0x4c(sp)
	.option rvc
a_1472e: c.li	a3, 0x1d
a_14730: c.addi4spn	a2, sp, 0x30
	.option norvc
a_14732: addi	a1, zero, 0xd0
	.option rvc
a_14736: c.mv	a0, s1
a_14738: .4byte 0xb1ef40ef	/* jal	ra, 0x8a56 */
a_1473c: c.j	a_14098
a_1473e: c.li	a1, 0x4
a_14740: c.mv	a0, s1
a_14742: .4byte 0xc64ff0ef	/* jal	ra, 0x13ba6 */
a_14746: c.j	a_14098
a_14748: c.li	a1, 0x3
a_1474a: c.mv	a0, s1
a_1474c: .4byte 0xc5aff0ef	/* jal	ra, 0x13ba6 */
	.option norvc
a_14750: auipc	a5, 0x1fff8
a_14754: lbu	a5, 0x44(a5)
a_14758: bne	a5, zero, a_14098
a_1475c: lui	a5, 0x40
	.option rvc
a_14760: c.lw	a5, 0x48(a5)
a_14762: c.li	a2, 0x8
a_14764: c.li	a1, 0x0
a_14766: c.addi4spn	a0, sp, 0x24
a_14768: c.jalr	a5
a_1476a: c.addi4spn	a2, sp, 0x30
a_1476c: c.li	a1, 0x4
a_1476e: c.li	a0, 0x1
a_14770: .4byte 0xb39f30ef	/* jal	ra, 0x82a8 */
	.option norvc
a_14774: lbu	a5, 0x34(sp)
a_14778: lbu	a4, 0x33(sp)
	.option rvc
a_1477c: c.li	a3, 0x8
a_1477e: c.slli	a5, 0x8
a_14780: c.or	a5, a4
	.option norvc
a_14782: sh	a5, 0x24(sp)
a_14786: lbu	a5, 0x36(sp)
a_1478a: lbu	a4, 0x35(sp)
	.option rvc
a_1478e: c.addi4spn	a2, sp, 0x24
a_14790: c.slli	a5, 0x8
a_14792: c.or	a5, a4
	.option norvc
a_14794: sh	a5, 0x26(sp)
a_14798: lbu	a5, 0x38(sp)
a_1479c: lbu	a4, 0x37(sp)
a_147a0: addi	a1, zero, 0xd2
	.option rvc
a_147a4: c.slli	a5, 0x8
a_147a6: c.or	a5, a4
	.option norvc
a_147a8: sh	a5, 0x28(sp)
	.option rvc
a_147ac: c.j	a_14736
a_147ae: c.li	a1, 0x0
a_147b0: c.mv	a0, s1
a_147b2: .4byte 0xbf4ff0ef	/* jal	ra, 0x13ba6 */
a_147b6: c.li	a0, 0x0
a_147b8: .4byte 0xa55f30ef	/* jal	ra, 0x820c */
a_147bc: c.li	a0, 0x0
a_147be: .4byte 0xf8ffb0ef	/* jal	ra, 0x1074c */
	.option norvc
a_147c2: jal	zero, a_14098
	.option rvc
a_147c6: c.li	a1, 0x2
a_147c8: c.mv	a0, s1
a_147ca: .4byte 0xbdcff0ef	/* jal	ra, 0x13ba6 */
a_147ce: c.li	a0, 0x0
a_147d0: .4byte 0xa9efe0ef	/* jal	ra, 0x12a6e */
a_147d4: c.li	a0, 0x1
a_147d6: .4byte 0xa98fe0ef	/* jal	ra, 0x12a6e */
a_147da: c.li	a0, 0x2
a_147dc: .4byte 0xa92fe0ef	/* jal	ra, 0x12a6e */
	.option norvc
a_147e0: jal	zero, a_14098
a_147e4: addi	a4, zero, 0xff
a_147e8: bne	a5, a4, a_1491a
a_147ec: lbu	a4, 0x1(s0)
a_147f0: bne	a4, a5, a_1491a
	.option rvc
a_147f4: c.li	a1, 0x2
a_147f6: c.mv	a0, s1
a_147f8: .4byte 0xbaeff0ef	/* jal	ra, 0x13ba6 */
a_147fc: .4byte 0xf0ffb0ef	/* jal	ra, 0x1070a */
	.option norvc
a_14800: lhu	a5, 0x2(s0)
	.option rvc
a_14804: c.lui	a4, 0x1
	.option norvc
a_14806: beq	a5, a4, a_1482e
	.option rvc
a_1480a: c.lui	a4, 0x2
	.option norvc
a_1480c: beq	a5, a4, a_14838
	.option rvc
a_14810: c.bnez	a5, a_14848
a_14812: c.li	a0, 0x0
a_14814: .4byte 0xa5afe0ef	/* jal	ra, 0x12a6e */
a_14818: c.li	a0, 0x1
a_1481a: .4byte 0xa86fe0ef	/* jal	ra, 0x12aa0 */
a_1481e: c.li	a0, 0x2
a_14820: .4byte 0xa80fe0ef	/* jal	ra, 0x12aa0 */
a_14824: c.li	a2, 0x1
	.option norvc
a_14826: addi	a1, zero, 0xbc
a_1482a: jal	zero, a_1411a
	.option rvc
a_1482e: c.li	a0, 0x1
a_14830: .4byte 0xa3efe0ef	/* jal	ra, 0x12a6e */
a_14834: c.li	a0, 0x0
a_14836: c.j	a_1481a
a_14838: c.li	a0, 0x2
a_1483a: .4byte 0xa34fe0ef	/* jal	ra, 0x12a6e */
a_1483e: c.li	a0, 0x0
a_14840: .4byte 0xa60fe0ef	/* jal	ra, 0x12aa0 */
a_14844: c.li	a0, 0x1
a_14846: c.j	a_14820
	.option norvc
a_14848: lui	s3, 0x40
a_1484c: lw	a5, 0x48(s3)
a_14850: addi	a2, zero, 0x70
	.option rvc
a_14854: c.li	a1, 0x0
a_14856: c.addi4spn	a0, sp, 0x30
a_14858: c.jalr	a5
	.option norvc
a_1485a: lw	a5, 0x48(s3)
	.option rvc
a_1485e: c.li	a2, 0xc
a_14860: c.li	a1, 0x0
a_14862: c.addi4spn	a0, sp, 0x18
a_14864: c.jalr	a5
	.option norvc
a_14866: lw	a5, 0x48(s3)
	.option rvc
a_1486a: c.addi	s2, -0x2
a_1486c: c.li	a2, 0xc
a_1486e: c.addi4spn	a0, sp, 0x24
a_14870: c.li	a1, 0x0
a_14872: c.slli	s2, 0x10
a_14874: c.jalr	a5
	.option norvc
a_14876: srli	s2, s2, 0x10
a_1487a: srli	s2, s2, 0x1
	.option rvc
a_1487e: c.li	a2, 0x0
a_14880: c.li	a5, 0x0
a_14882: c.li	a4, 0x0
a_14884: c.li	a3, 0x0
	.option norvc
a_14886: addi	a0, zero, 0x7ff
	.option rvc
a_1488a: c.lui	a6, 0x1
a_1488c: c.lui	a7, 0x2
	.option norvc
a_1488e: bltu	a2, s2, a_148b4
	.option rvc
a_14892: c.addi4spn	a1, sp, 0x30
	.option norvc
a_14894: addi	a2, zero, 0x70
	.option rvc
a_14898: c.li	a0, 0x0
a_1489a: .4byte 0xa24fe0ef	/* jal	ra, 0x12abe */
a_1489e: c.addi4spn	a1, sp, 0x18
a_148a0: c.li	a2, 0xc
a_148a2: c.li	a0, 0x1
a_148a4: .4byte 0xa1afe0ef	/* jal	ra, 0x12abe */
a_148a8: c.li	a2, 0xc
a_148aa: c.addi4spn	a1, sp, 0x24
a_148ac: c.li	a0, 0x2
a_148ae: .4byte 0xa10fe0ef	/* jal	ra, 0x12abe */
a_148b2: c.j	a_14824
a_148b4: c.addi	a2, 0x1
	.option norvc
a_148b6: slli	a1, a2, 0x1
	.option rvc
a_148ba: c.add	a1, s0
	.option norvc
a_148bc: lhu	a1, 0x0(a1)
a_148c0: bltu	a0, a1, a_148de
a_148c4: addi	t1, a3, 0x1
a_148c8: addi	t3, sp, 0xa0
	.option rvc
a_148cc: c.slli	a3, 0x1
a_148ce: c.add	a3, t3
	.option norvc
a_148d0: sh	a1, -0x70(a3)
a_148d4: andi	a3, t1, 0xff
a_148d8: andi	a2, a2, 0xff
	.option rvc
a_148dc: c.j	a_1488e
	.option norvc
a_148de: and	t1, a1, a6
a_148e2: beq	t1, zero, a_148fc
a_148e6: addi	t1, a4, 0x1
a_148ea: addi	t3, sp, 0xa0
	.option rvc
a_148ee: c.slli	a4, 0x1
a_148f0: c.add	a4, t3
	.option norvc
a_148f2: sh	a1, -0x88(a4)
a_148f6: andi	a4, t1, 0xff
	.option rvc
a_148fa: c.j	a_148d8
	.option norvc
a_148fc: and	t1, a1, a7
a_14900: beq	t1, zero, a_148d8
a_14904: addi	t1, a5, 0x1
a_14908: addi	t3, sp, 0xa0
	.option rvc
a_1490c: c.slli	a5, 0x1
a_1490e: c.add	a5, t3
	.option norvc
a_14910: sh	a1, -0x7c(a5)
a_14914: andi	a5, t1, 0xff
	.option rvc
a_14918: c.j	a_148d8
a_1491a: c.addi	s2, -0x2
	.option norvc
a_1491c: slli	a4, s2, 0x10
	.option rvc
a_14920: c.srli	a4, 0x10
a_14922: c.li	a5, 0x8
	.option norvc
a_14924: bltu	a5, a4, a_14098
	.option rvc
a_14928: c.li	a1, 0x2
a_1492a: c.mv	a0, s1
a_1492c: .4byte 0xa7aff0ef	/* jal	ra, 0x13ba6 */
a_14930: .4byte 0xddbfb0ef	/* jal	ra, 0x1070a */
	.option norvc
a_14934: lbu	a5, 0x0(s0)
a_14938: lbu	a4, 0x1(s0)
a_1493c: andi	a2, s2, 0xff
	.option rvc
a_14940: c.slli	a5, 0x8
a_14942: c.or	a5, a4
	.option norvc
a_14944: sh	a5, 0x30(sp)
a_14948: sb	a2, 0x32(sp)
a_1494c: lui	a5, 0x40
	.option rvc
a_14950: c.lw	a5, 0x4c(a5)
	.option norvc
a_14952: addi	a1, s0, 0x2
a_14956: addi	a0, sp, 0x33
	.option rvc
a_1495a: c.jalr	a5
	.option norvc
a_1495c: lhu	a5, 0x30(sp)
a_14960: addi	a4, zero, 0x7ff
a_14964: bltu	a4, a5, a_1497c
a_14968: sb	zero, 0x3b(sp)
a_1496c: lbu	a0, 0x3b(sp)
a_14970: .4byte 0x89df30ef	/* jal	ra, 0x820c */
	.option rvc
a_14974: c.addi4spn	a0, sp, 0x30
a_14976: .4byte 0x892fe0ef	/* jal	ra, 0x12a08 */
a_1497a: c.j	a_14824
	.option norvc
a_1497c: slli	a4, a5, 0x13
a_14980: bge	a4, zero, a_1498a
	.option rvc
a_14984: c.li	a4, 0x1
	.option norvc
a_14986: sb	a4, 0x3b(sp)
a_1498a: slli	a4, a5, 0x12
a_1498e: bge	a4, zero, a_1496c
	.option rvc
a_14992: c.li	a5, 0x2
	.option norvc
a_14994: sb	a5, 0x3b(sp)
	.option rvc
a_14998: c.j	a_1496c
a_1499a: .2byte 0x263d	/* c.jal	0x14cc8 <a_14c86+0x42> */
a_1499c: c.swsp	a0, 0x30(sp)
a_1499e: c.li	a3, 0x4
a_149a0: c.addi4spn	a2, sp, 0x30
	.option norvc
a_149a2: addi	a1, zero, 0xc1
	.option rvc
a_149a6: c.mv	a0, s1
a_149a8: .4byte 0x9a4ff0ef	/* jal	ra, 0x13b4c */
	.option norvc
a_149ac: jal	zero, a_14098
a_149b0: lbu	a0, 0x0(s0)
a_149b4: .4byte 0x41d000ef	/* jal	ra, 0x155d0 <a_14c86+0x94a> */
	.option rvc
a_149b8: c.li	a2, 0x1
	.option norvc
a_149ba: addi	a1, zero, 0xbb
a_149be: jal	zero, a_1411a
a_149c2: lbu	a0, 0x0(s0)
	.option rvc
a_149c6: c.li	a1, 0x1
	.option norvc
a_149c8: sltu	a0, zero, a0
a_149cc: .4byte 0x179020ef	/* jal	ra, 0x17344 <a_14c86+0x26be> */
a_149d0: jal	zero, a_14098
a_149d4: lbu	a5, 0x0(s0)
	.option rvc
a_149d8: c.beqz	a5, a_149e2
a_149da: .4byte 0xc8bf50ef	/* jal	ra, 0xa664 */
	.option norvc
a_149de: jal	zero, a_14098
a_149e2: .4byte 0xcc9f50ef	/* jal	ra, 0xa6aa */
a_149e6: jal	zero, a_14098
a_149ea: lbu	a2, 0x0(s0)
a_149ee: addi	a1, zero, 0xa7
	.option rvc
a_149f2: c.mv	a0, s1
a_149f4: .4byte 0x1b9010ef	/* jal	ra, 0x163ac <a_14c86+0x1726> */
	.option norvc
a_149f8: jal	zero, a_14098
a_149fc: lbu	a0, 0x0(s0)
	.option rvc
a_14a00: c.li	a4, 0x4
	.option norvc
a_14a02: addi	a5, a0, -0x1
a_14a06: andi	a5, a5, 0xff
a_14a0a: bltu	a4, a5, a_14a12
a_14a0e: .4byte 0xce7f60ef	/* jal	ra, 0xb6f4 */
a_14a12: lbu	a2, 0x0(s0)
a_14a16: addi	a1, zero, 0xa2
a_14a1a: jal	zero, a_1411a
	.option rvc
a_14a1e: c.li	s3, 0x0
	.option norvc
a_14a20: jal	zero, a_142ee
	.option rvc
a_14a24: c.li	a2, 0x1
a_14a26: c.li	a1, 0x0
	.option norvc
a_14a28: auipc	a0, 0xffff5
a_14a2c: addi	a0, a0, -0x520
a_14a30: .4byte 0xabff40ef	/* jal	ra, 0x94ee */
	.option rvc
a_14a34: c.li	a1, 0x0
a_14a36: c.mv	a0, s1
a_14a38: .4byte 0xd46ff0ef	/* jal	ra, 0x13f7e */
	.option norvc
a_14a3c: jal	zero, a_14098
a_14a40: andi	a1, s2, 0xff
	.option rvc
a_14a44: c.mv	a0, s0
a_14a46: .4byte 0x8adf40ef	/* jal	ra, 0x92f2 */
	.option norvc
a_14a4a: bne	a0, zero, a_14098
a_14a4e: addi	a1, zero, 0xa4
a_14a52: jal	zero, a_141a4
a_14a56: andi	a1, s2, 0xff
	.option rvc
a_14a5a: c.mv	a0, s0
a_14a5c: .4byte 0x897f40ef	/* jal	ra, 0x92f2 */
	.option norvc
a_14a60: bne	a0, zero, a_14098
	.option rvc
a_14a64: c.li	a3, 0x0
	.option norvc
a_14a66: addi	a2, zero, 0x64
	.option rvc
a_14a6a: c.li	a1, 0x0
	.option norvc
a_14a6c: auipc	a0, 0xffff4
a_14a70: addi	a0, a0, 0x3ac
a_14a74: .4byte 0xeb0f40ef	/* jal	ra, 0x9124 */
a_14a78: addi	a2, zero, 0xc8
	.option rvc
a_14a7c: c.li	a1, 0x0
a_14a7e: c.li	a3, 0x0
	.option norvc
a_14a80: auipc	a0, 0xffff5
a_14a84: addi	a0, a0, -0x98
a_14a88: .4byte 0xe9cf40ef	/* jal	ra, 0x9124 */
	.option rvc
a_14a8c: c.li	a2, 0x1
	.option norvc
a_14a8e: addi	a1, zero, 0xa5
a_14a92: jal	zero, a_1411a
	.option rvc
a_14a96: c.addi	a4, 0x1
a_14a98: c.addi	a5, 0x1
	.option norvc
a_14a9a: bne	a1, a4, a_143b6
a_14a9e: lui	a5, 0x40
	.option rvc
a_14aa2: c.lw	a5, 0x4c(a5)
a_14aa4: c.li	a2, 0x4
a_14aa6: c.jalr	a5
a_14aa8: .4byte 0xe90fe0ef	/* jal	ra, 0x13138 */
a_14aac: c.li	a1, 0x0
a_14aae: c.mv	a0, s1
a_14ab0: .4byte 0xb5eff0ef	/* jal	ra, 0x13e0e */
a_14ab4: c.li	a2, 0x1
	.option norvc
a_14ab6: addi	a1, zero, 0xa9
	.option rvc
a_14aba: c.mv	a0, s1
a_14abc: .4byte 0xcaaff0ef	/* jal	ra, 0x13f66 */
a_14ac0: c.li	a3, 0x0
	.option norvc
a_14ac2: addi	a2, zero, 0x64
	.option rvc
a_14ac6: c.li	a1, 0x0
	.option norvc
a_14ac8: auipc	a0, 0xffff4
a_14acc: addi	a0, a0, 0x350
a_14ad0: jal	zero, a_14258
	.option rvc
a_14ad4: c.li	a2, 0x2
	.option norvc
a_14ad6: jal	zero, a_143c4
	.option rvc
a_14ada: c.li	a5, 0x1
	.option norvc
a_14adc: bne	s2, a5, a_14af4
a_14ae0: lbu	a4, 0x0(s0)
	.option rvc
a_14ae4: c.li	a5, 0x2
	.option norvc
a_14ae6: bne	a4, a5, a_14098
	.option rvc
a_14aea: c.mv	a0, s1
a_14aec: .4byte 0xb75fe0ef	/* jal	ra, 0x13660 */
	.option norvc
a_14af0: jal	zero, a_14098
a_14af4: addi	a5, zero, 0x100
a_14af8: bne	s2, a5, a_14098
a_14afc: lbu	a4, 0xff(s0)
a_14b00: addi	a5, zero, 0x5a
a_14b04: bne	a4, a5, a_14a34
a_14b08: addi	a4, gp, 0x60
a_14b0c: lui	a5, 0x40
	.option rvc
a_14b10: c.lw	a0, 0x0(a4)
a_14b12: c.lw	a5, 0x4c(a5)
	.option norvc
a_14b14: addi	a2, zero, 0x100
	.option rvc
a_14b18: c.mv	a1, s0
a_14b1a: c.jalr	a5
a_14b1c: .4byte 0xb38fe0ef	/* jal	ra, 0x12e54 */
a_14b20: c.mv	a0, s1
a_14b22: .4byte 0xb3ffe0ef	/* jal	ra, 0x13660 */
a_14b26: c.li	a3, 0x0
	.option norvc
a_14b28: addi	a2, zero, 0x64
	.option rvc
a_14b2c: c.li	a1, 0x0
	.option norvc
a_14b2e: auipc	a0, 0xffff5
a_14b32: addi	a0, a0, -0x520
a_14b36: jal	zero, a_14258
a_14b3a: .4byte 0xb27fd0ef	/* jal	ra, 0x12660 */
	.option rvc
a_14b3e: c.li	a3, 0x1
a_14b40: c.mv	a2, s0
	.option norvc
a_14b42: addi	a1, zero, 0xba
	.option rvc
a_14b46: c.mv	a0, s1
a_14b48: .4byte 0xb50ff0ef	/* jal	ra, 0x13e98 */
	.option norvc
a_14b4c: jal	zero, a_14098
a_14b50: addi	a5, zero, 0x100
a_14b54: bne	s2, a5, a_14098
a_14b58: lbu	a4, 0xff(s0)
a_14b5c: addi	a5, zero, 0x5a
a_14b60: bne	a4, a5, a_14a34
a_14b64: addi	a4, gp, 0x58
a_14b68: lui	a5, 0x40
	.option rvc
a_14b6c: c.lw	a0, 0x0(a4)
a_14b6e: c.lw	a5, 0x4c(a5)
	.option norvc
a_14b70: addi	a2, zero, 0x100
	.option rvc
a_14b74: c.mv	a1, s0
a_14b76: c.jalr	a5
a_14b78: .4byte 0xb6efe0ef	/* jal	ra, 0x12ee6 */
a_14b7c: c.li	a1, 0x0
a_14b7e: c.li	a0, 0x1
a_14b80: .4byte 0xacffd0ef	/* jal	ra, 0x1264e */
a_14b84: c.mv	a0, s1
a_14b86: .4byte 0xb4bfe0ef	/* jal	ra, 0x136d0 */
a_14b8a: c.j	a_14b26
a_14b8c: c.li	a4, 0x1
	.option norvc
a_14b8e: bgeu	a4, s2, a_14098
a_14b92: lbu	a5, 0x0(s0)
a_14b96: beq	a5, a4, a_14bc0
	.option rvc
a_14b9a: c.beqz	a5, a_14bb8
a_14b9c: c.li	a4, 0x2
	.option norvc
a_14b9e: beq	a5, a4, a_14c50
	.option rvc
a_14ba2: c.li	a4, 0x3
	.option norvc
a_14ba4: bne	a5, a4, a_14098
a_14ba8: .4byte 0x7eb020ef	/* jal	ra, 0x17b92 <a_14c86+0x2f0c> */
a_14bac: lbu	a5, 0x1(s0)
	.option rvc
a_14bb0: c.beqz	a5, a_14c78
a_14bb2: .4byte 0xcd2fe0ef	/* jal	ra, 0x13084 */
a_14bb6: c.j	a_14bfa
a_14bb8: .4byte 0x7db020ef	/* jal	ra, 0x17b92 <a_14c86+0x2f0c> */
a_14bbc: c.li	a2, 0x0
a_14bbe: c.j	a_14c42
a_14bc0: .4byte 0x7d3020ef	/* jal	ra, 0x17b92 <a_14c86+0x2f0c> */
a_14bc4: c.beqz	a0, a_14c32
	.option norvc
a_14bc6: addi	a5, zero, 0x102
a_14bca: bne	s2, a5, a_14098
a_14bce: lbu	a4, 0x101(s0)
a_14bd2: addi	a5, zero, 0x5a
a_14bd6: bne	a4, a5, a_14c28
a_14bda: lbu	a5, 0x1(s0)
a_14bde: addi	a1, s0, 0x2
	.option rvc
a_14be2: c.beqz	a5, a_14c10
	.option norvc
a_14be4: addi	a4, gp, 0x68
a_14be8: lui	a5, 0x40
	.option rvc
a_14bec: c.lw	a5, 0x4c(a5)
a_14bee: c.lw	a0, 0x0(a4)
	.option norvc
a_14bf0: addi	a2, zero, 0x100
	.option rvc
a_14bf4: c.jalr	a5
a_14bf6: .4byte 0xc5cfe0ef	/* jal	ra, 0x13052 */
a_14bfa: c.li	a3, 0x0
	.option norvc
a_14bfc: addi	a2, zero, 0x64
	.option rvc
a_14c00: c.li	a1, 0x0
	.option norvc
a_14c02: auipc	a0, 0xffff5
a_14c06: addi	a0, a0, -0x5f4
a_14c0a: .4byte 0xd1af40ef	/* jal	ra, 0x9124 */
	.option rvc
a_14c0e: c.j	a_14bbc
	.option norvc
a_14c10: addi	a4, gp, 0x64
a_14c14: lui	a5, 0x40
	.option rvc
a_14c18: c.lw	a5, 0x4c(a5)
a_14c1a: c.lw	a0, 0x0(a4)
	.option norvc
a_14c1c: addi	a2, zero, 0x100
	.option rvc
a_14c20: c.jalr	a5
a_14c22: .4byte 0xb26fe0ef	/* jal	ra, 0x12f48 */
a_14c26: c.j	a_14bfa
a_14c28: c.li	a1, 0x0
a_14c2a: c.mv	a0, s1
a_14c2c: .4byte 0xb52ff0ef	/* jal	ra, 0x13f7e */
a_14c30: c.j	a_14bfa
	.option norvc
a_14c32: addi	a2, zero, 0xff
a_14c36: addi	a1, zero, 0xb9
	.option rvc
a_14c3a: c.mv	a0, s1
a_14c3c: .4byte 0xb2aff0ef	/* jal	ra, 0x13f66 */
a_14c40: c.li	a2, 0x1
	.option norvc
a_14c42: lbu	a1, 0x1(s0)
	.option rvc
a_14c46: c.mv	a0, s1
a_14c48: .4byte 0xaf9fe0ef	/* jal	ra, 0x13740 */
	.option norvc
a_14c4c: jal	zero, a_14098
a_14c50: .4byte 0x743020ef	/* jal	ra, 0x17b92 <a_14c86+0x2f0c> */
	.option rvc
a_14c54: c.beqz	a0, a_14c6c
	.option norvc
a_14c56: lbu	a1, 0x2(s0)
a_14c5a: addi	a5, zero, 0x23
a_14c5e: bltu	a5, a1, a_14098
a_14c62: lbu	a0, 0x1(s0)
a_14c66: .4byte 0x525020ef	/* jal	ra, 0x1798a <a_14c86+0x2d04> */
	.option rvc
a_14c6a: c.j	a_149b8
	.option norvc
a_14c6c: addi	a2, zero, 0xff
a_14c70: addi	a1, zero, 0xb9
a_14c74: jal	zero, a_1411a
a_14c78: .4byte 0xb02fe0ef	/* jal	ra, 0x12f7a */
	.option rvc
a_14c7c: c.j	a_14bfa
a_14c7e: c.li	a1, 0x2
a_14c80: c.mv	a0, s1
a_14c82: .4byte 0x98cff0ef	/* jal	ra, 0x13e0e */
	.option norvc
a_14c86: jal	zero, a_141bc
