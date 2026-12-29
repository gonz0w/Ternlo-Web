ExUnit.start()

defmodule CatalogTest do
  use ExUnit.Case
  @gold File.read!(Path.expand("../examples/views/page.html", __DIR__))
  @row hd(Regex.run(~r/<li>.*<\/li>/, @gold))
  @empty "<section><h1>Empty</h1><ul></ul></section>"

  setup_all do
    [_, package, _] = System.argv()
    {gate, ref, port} = Catalog.start(package, self())
    on_exit(fn -> Ternlo.BrowserLoopback.stop(ref) end)
    %{gate: gate, port: port}
  end

  test "another checked module cannot claim raw HTML or a raw destination" do
    [_, package, _] = System.argv()

    modules =
      for file <- ["http", "routes"], into: %{} do
        path = Path.join([package, "src", file <> ".ternlo"])
        {path, File.read!(path)}
      end

    for {type, expression} <- [
          {"http.CheckedHtml", "http.CheckedHtml(value: raw)"},
          {"routes.LocalUrl", "routes.LocalUrl(path: raw)"},
          {"String", "http.html_string(raw)"},
          {"String", "routes.href(raw)"}
        ] do
      caller = """
      module web.caller
      import web.http
      import web.routes
      pub pure fn claim(raw: String) -> #{type} { #{expression} }
      """

      assert {:error, "caller", [%{code: code}]} =
               Ternlo.Project.check(Map.put(modules, "caller", caller))

      assert code in ["E1001", "E1004"]
    end
  end

  # The test supplies model data across the checked module boundary. All output
  # comes from the loaded Ternlo functions, including the named URL builder.
  defp link(id, q, page), do: apply(:"web.routes", :item_url, [id, q, page])
  defp html(:none), do: :none
  defp html({:some, value}), do: apply(:"web.http", :html_string, [value])

  defp page(title, note, items),
    do: html(apply(:"web.http", :render_page, [{:Page, title, note, items}]))

  defp row(item), do: html(apply(:"web.http", :render_row, [item]))

  test "one row serves both contexts with optional and ordered data" do
    {:some, url} = link(7, {:some, "a b"}, {:some, 2})
    item = {:Item, "A < B & C > D", "\"Sam's\" & more", url}
    assert page("Tea & coffee", {:some, "Café <open>"}, [item]) == @gold
    assert row(item) == @row
    assert page("Empty", :none, []) == @empty
    second = {:Item, "javascript:example", "", url}

    assert row(second) ==
             ~s(<li><a href="/items/7?q=a%20b&amp;page=2" title="">javascript:example</a></li>)

    assert page("Two", :none, [item, second]) ==
             "<section><h1>Two</h1><ul>#{@row}#{row(second)}</ul></section>"
  end

  test "Unicode, pre-existing entities, literal quotes and URL separators" do
    {:some, url} = link(7, {:some, "a b&é🐦/+=€~"}, {:some, 2})
    data = "éé 🐦 👩‍💻 ❤️ \"' <&> &amp;"

    assert row({:Item, data, data, url}) ==
             ~s(<li><a href="/items/7?q=a%20b%26%C3%A9%F0%9F%90%A6%2F%2B%3D%E2%82%AC~&amp;page=2" title="éé 🐦 👩‍💻 ❤️ &quot;&#39; &lt;&amp;&gt; &amp;amp;">éé 🐦 👩‍💻 ❤️ "' &lt;&amp;&gt; &amp;amp;</a></li>)

    {:some, plain} = link(7, :none, :none)
    assert apply(:"web.routes", :href, [plain]) == "/items/7"
    {:some, paged} = link(7, :none, {:some, 2})
    assert apply(:"web.routes", :href, [paged]) == "/items/7?page=2"
  end

  test "invalid data yields no partial output and limits count encoded bytes" do
    assert :none = link(0, :none, :none)
    assert :none = link(7, :none, {:some, 0})
    assert :none = link(7, {:some, "a\0b"}, :none)
    n = 256 - byte_size("/items/7?q=%C3%A9&page=2")
    {:some, url} = link(7, {:some, String.duplicate("a", n) <> "é"}, {:some, 2})
    assert byte_size(apply(:"web.routes", :href, [url])) == 256
    assert :none = link(7, {:some, String.duplicate("a", n + 1) <> "é"}, {:some, 2})

    for bad <- ["\0x", "é\0🐦", "x\0"] do
      assert :none = page(bad, :none, [])
      assert :none = page("title", {:some, bad}, [])
      assert :none = row({:Item, bad, "hint", url})
      assert :none = row({:Item, "label", bad, url})
    end

    {:some, short} = link(7, :none, :none)
    item = {:Item, "label", "", short}
    assert is_binary(page("", :none, List.duplicate(item, 20)))
    assert :none = page("", :none, List.duplicate(item, 21))
    prefix = String.duplicate("x", 4096 - byte_size(page("&🐦", :none, [])))
    assert byte_size(page(prefix <> "&🐦", :none, [])) == 4096
    assert :none = page(prefix <> "&🐦!", :none, [])
    assert :none = apply(:"web.http", :document, [{:Page, prefix <> "&🐦", :none, []}])
  end

  defp read(socket, acc) do
    case :gen_tcp.recv(socket, 0, 3000) do
      {:ok, data} -> read(socket, acc <> data)
      {:error, :closed} -> acc
    end
  end

  defp request(port, path, status, method \\ "GET") do
    {:ok, socket} = :gen_tcp.connect({127, 0, 0, 1}, port, [:binary, active: false], 1000)

    form =
      if method == "POST",
        do: "Content-Length: 0\r\nContent-Type: application/x-www-form-urlencoded\r\n",
        else: ""

    :ok = :gen_tcp.send(socket, "#{method} #{path} HTTP/1.1\r\nHost: 127.0.0.1\r\n#{form}\r\n")
    [head, body] = :binary.split(read(socket, ""), "\r\n\r\n")
    assert head =~ "HTTP/1.1 #{status} "
    assert head =~ "cache-control: private, no-store"
    assert head =~ "content-security-policy: default-src 'none'"
    assert head =~ "x-content-type-options: nosniff"
    assert head =~ "content-length: #{byte_size(body)}"
    if status == 200, do: assert(head =~ "content-type: text/html; charset=utf-8")
    if status == 405, do: assert(head =~ "allow: GET")
    body
  end

  test "public pages and fragment on the checked listener", %{port: port, gate: gate} do
    home = request(port, "/", 200)
    assert home =~ "<main>#{@gold}</main>"
    refute home =~ "<script"
    assert request(port, "/region", 200) == @row
    assert request(port, "/empty", 200) =~ @empty
    assert request(port, "/items/7?q=a%20b&page=2", 200) =~ "<h1>A &lt; B &amp; C &gt; D</h1>"
    request(port, "/items/8", 404)
    request(port, "/", 405, "POST")
    assert %{attempts: 0, board: []} = Ternlo.Feedback.snapshot(gate)
  end
end
