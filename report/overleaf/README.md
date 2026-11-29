# Overleaf 使用说明

本目录只有一份 `main.tex`，内容与 `report/report.md` 一致（论文格式：摘要、关键词、五节正文、参考文献、四个附录）。

## 必须用 XeLaTeX 或 LuaLaTeX 编译

`ctexart` 的中文字体（Fandol）只在 XeLaTeX / LuaLaTeX 下可用。**Overleaf 默认是 pdfLaTeX，直接用会报这个错**：

```
Critical Class ctexart Error: CTeX fontset `fandol' is unavailable in current mode.
pdfTeX error: pdflatex (file unihei72): Font unihei72 at 864 not found
==> Fatal error occurred, no output PDF file produced!
```

这不是文档内容的问题，是编译器选错了。

### 修改方法

1. 打开 Overleaf 项目；
2. 左上角点 **Menu**（有个 ☰ 图标）；
3. 找到 **Compiler**，下拉改成 **XeLaTeX**；
4. 回到编辑器，点 **Recompile**。

如果改完还是旧的报错，点 **Recompile from scratch**（清缓存）再试一次。

> 文件第一行加了 `% !TEX program = xelatex`，并在导言区加了一个检查：如果误用 pdfLaTeX，会直接给出 “must be compiled with XeLaTeX or LuaLaTeX” 的提示，而不是一堆字体错误。

## 常见问题

**中文不显示或字体报错。** Overleaf 默认使用 Fandol 字体，一般可直接编译。若仍报字体错误，在导言区加：

```latex
\setCJKmainfont{FandolSong}
\setCJKsansfont{FandolHei}
```

**代码块里的中文间距奇怪。** `Verbatim` 使用等宽字体，中文字符宽度会与英文不同。可以给等宽环境指定中文字体：

```latex
\setCJKmonofont{FandolFang}
```

**想要架构图。** 把组件图导出为 `fig.png` 放到同目录，在 3.2 节后加：

```latex
\begin{figure}[h]
  \centering
  \includegraphics[width=0.9\textwidth]{fig.png}
  \caption{系统组件与信任边界}
\end{figure}
```

并在导言区加 `\usepackage{graphicx}`。

**想要目录。** 在 `\maketitle` 后加 `\tableofcontents`，然后编译两次（XeLaTeX 需要两遍）。

## 与 Markdown 版本的关系

- `report/report.md` 是源稿，便于修改和 Git diff；
- `main.tex` 是排版稿，内容应当同步；
- 如果改了报告内容，记得两边一起改，或告诉我，我来同步。

## 已知差异

- Markdown 里的 Mermaid 图在 LaTeX 中不会渲染，需要另存为图片；
- 表格在 LaTeX 中固定了列宽，文字过长会自动换行，可能与 Markdown 的宽度观感不同。
