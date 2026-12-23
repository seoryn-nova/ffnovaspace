Shader "BRMobile/Plant/SpeedTreeRampHue_PreZ" {
	Properties {
		_MainTex ("Texture", 2D) = "white" {}
		_Cutoff ("CutOff", Range(0, 1)) = 0.5
		_FadeTex ("Fade", 2D) = "white" {}
		_HueVariation ("Hue Variation", Vector) = (1,0.5,0,0.1)
		_RampTex ("Ramp Texture", 2D) = "white" {}
		[VectorSliderField(Ramptrength,0, 4, TrunkStrength,0, 4, SSSStrength(Only High),0,1,DiffStrength(Only Low),0,4,160,4)] _Params ("Ramp Strength(X)Trunk Strength(Y)SSS Strength(Z)", Vector) = (2,2,0.01,1.2)
	}
	//DummyShaderTextExporter
	SubShader{
		Tags { "RenderType"="Opaque" }
		LOD 200

		Pass
		{
			HLSLPROGRAM
			#pragma vertex vert
			#pragma fragment frag

			float4x4 unity_ObjectToWorld;
			float4x4 unity_MatrixVP;
			float4 _MainTex_ST;

			struct Vertex_Stage_Input
			{
				float4 pos : POSITION;
				float2 uv : TEXCOORD0;
			};

			struct Vertex_Stage_Output
			{
				float2 uv : TEXCOORD0;
				float4 pos : SV_POSITION;
			};

			Vertex_Stage_Output vert(Vertex_Stage_Input input)
			{
				Vertex_Stage_Output output;
				output.uv = (input.uv.xy * _MainTex_ST.xy) + _MainTex_ST.zw;
				output.pos = mul(unity_MatrixVP, mul(unity_ObjectToWorld, input.pos));
				return output;
			}

			Texture2D<float4> _MainTex;
			SamplerState sampler_MainTex;

			struct Fragment_Stage_Input
			{
				float2 uv : TEXCOORD0;
			};

			float4 frag(Fragment_Stage_Input input) : SV_TARGET
			{
				return _MainTex.Sample(sampler_MainTex, input.uv.xy);
			}

			ENDHLSL
		}
	}
	//CustomEditor "TreeRampInspector"
}