<!-- 示例节选：来自合成样例输入，非正式案例结果 -->
<!-- scipdf-parse scipdf-parse/v1 | source sha256:5dff92d4fd89a860 -->
# A Layout-Aware Sample Paper for Parsing Tests
<!-- block:p0001-b000 page:1 -->

<!-- ===== page 1 ===== -->


A Layout-Aware Sample Paper for Parsing Tests
<!-- block:p0001-b000 page:1 bbox:[72.0,62.9,439.2,84.9] -->

Alice Author and Bob Builder
<!-- block:p0001-b001 page:1 bbox:[72.0,89.2,199.8,103.0] -->

## Abstract
<!-- block:p0001-b002 page:1 bbox:[72.0,118.2,116.6,133.4] -->

This sample abstract describes a synthetic paper used to verify column detection, table extraction and equation numbering. It is intentionally short but spans the full page width.
<!-- block:p0001-b003 page:1 bbox:[72.0,138.0,538.8,165.1] -->

## 1. Introduction
<!-- block:p0001-b004 page:1 bbox:[72.0,208.2,148.4,223.4] -->

Reading order matters for scientific papers. Two-column layouts break naive extraction tools. Our method restores the original flow of text. We evaluate on synthetic and real documents. The parser keeps an anchor for every line. Evidence can be traced back to each page.
<!-- block:p0001-b005 page:1 bbox:[72.0,225.8,277.4,303.8] -->

## 2. Method
<!-- block:p0001-b006 page:1 bbox:[72.0,310.2,123.3,325.4] -->

We project line boxes onto the x axis. Valleys in the histogram mark gutters. Full-width bands split the page vertically. Columns are read left to right per band.
<!-- block:p0001-b007 page:1 bbox:[72.0,327.8,242.5,379.8] -->

The energy relation is given by
<!-- block:p0001-b008 page:1 bbox:[322.0,225.8,451.4,238.8] -->

$$ E = mc ^{2} \tag{1} $$
<!-- block:p0001-b009 page:1 bbox:[322.0,244.5,522.2,259.0] -->

where c is the speed of light.
<!-- block:p0001-b010 page:1 bbox:[322.0,269.8,442.4,282.8] -->

*Table 1: Sample results.*
<!-- block:p0001-b011 page:1 bbox:[322.0,310.4,425.0,322.8] -->

...
