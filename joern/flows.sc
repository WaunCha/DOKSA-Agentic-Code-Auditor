// Exports every data flow from a user-input source to a dangerous sink as JSON.
// Usage:
//   joern --script joern/flows.sc --param cpgFile=out/cpg.bin --param outFile=out/flows.json

@main def exec(cpgFile: String, outFile: String) = {
  importCpg(cpgFile)

    // Sources:
  def sources = cpg.call.code(".*request\\.(args|form|values|json|cookies|headers|files).*")

    // Sinks:
  def sinks =
  cpg.call.name("execute|executemany").argument(1) ++
  cpg.call.name("system|popen|run|call|check_output|Popen|send_file|open|eval|exec").argument

  val flows = sinks.reachableByFlows(sources).l

  def esc(s: String): String =
    s.replace("\\", "\\\\").replace("\"", "\\\"").replace("\n", " ").replace("\r", " ")

  val json = flows.map { f =>
    val steps = f.elements.map { e =>
      val loc = e.location
      val line = loc.lineNumber.map(_.toString).getOrElse("-1")
      s"""{"file":"${esc(loc.filename)}","line":$line,"method":"${esc(loc.methodShortName)}","code":"${esc(e.code)}"}"""
    }.mkString("[", ",", "]")
    s"""{"steps":$steps}"""
  }.mkString("[\n", ",\n", "\n]")

  java.nio.file.Files.writeString(java.nio.file.Paths.get(outFile), json)
  println(s"[+] ${flows.size} flows written to $outFile")
}
